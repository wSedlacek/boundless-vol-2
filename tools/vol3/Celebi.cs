// Convert Y's battle idle into indexed poses at build time. No BCH decoder runs on the 3DS.
using System;
using System.IO;
using System.Linq;
using System.Numerics;
using System.Collections.Generic;
using SPICA.Formats.CtrH3D;
using SPICA.Formats.CtrH3D.Animation;
using SPICA.Formats.GFL;

class Celebi
{
    static H3D Scene(string path)
    {
        var bytes = File.ReadAllBytes(path);
        int start = BitConverter.ToInt32(bytes, 4);
        return H3D.Open(bytes.Skip(start).Take(BitConverter.ToInt32(bytes, 8) - start).ToArray());
    }

    static float Sample(H3DFloatKeyFrameGroup curve, int frame, float rest)
    {
        return curve.Exists ? curve.GetFrameValue(frame) : rest;
    }

    // The DS geometry engine holds 2048 visible polygons. Collapse short
    // interior body edges while preserving face, wing, and UV boundaries.
    static void Simplify(List<ushort> ids, List<int> batches, List<Vector3> points)
    {
        int start = batches[4], end = batches[8];
        var edges = new Dictionary<int, int>();
        for (int i = start; i < end; i += 3)
        for (int j = 0; j < 3; j++)
        {
            int a = ids[i+j], b = ids[i+(j+1)%3];
            int edge = (Math.Min(a,b) << 16) | Math.Max(a,b);
            edges.TryGetValue(edge, out int count);
            edges[edge] = count + 1;
        }
        var locked = new HashSet<int>();
        foreach (var pair in edges.Where(e => e.Value != 2)) {
            locked.Add(pair.Key >> 16);
            locked.Add(pair.Key & 65535);
        }
        var mapping = new Dictionary<int,ushort>();
        foreach (int pair in edges.Keys.OrderBy(e => Vector3.DistanceSquared(points[e >> 16], points[e & 65535])))
        {
            int a = pair >> 16, b = pair & 65535;
            if (locked.Contains(a) || locked.Contains(b)) continue;
            mapping[a] = (ushort)b;
            locked.Add(a);
            locked.Add(b);
            if (mapping.Count == 410) break;
        }
        int next = start;
        for (int i = start; i < end; i += 3) {
            for (int k = 0; k < 3; k++)
                if (mapping.TryGetValue(ids[i+k], out ushort to)) ids[i+k] = to;
            if (ids[i] == ids[i+1] || ids[i] == ids[i+2] || ids[i+1] == ids[i+2]) continue;
            for (int k = 0; k < 3; k++) ids[next++] = ids[i+k];
        }
        ids.RemoveRange(next, end - next);
        batches[8] -= end - next;
        batches[12] -= end - next;
    }

    static void Main()
    {
        var model = Scene("model").Models[0];
        var textures = Scene("textures").Textures;
        var bones = model.Skeleton;
        var motion = File.OpenRead("motion");
        motion.Position = 4;
        motion.Position = new BinaryReader(motion).ReadInt32();
        var idle = new GF1MotionPack(motion)[0].ToH3DSkeletalAnimation(bones);
        var curves = idle.Elements.ToDictionary(e => e.Name, e => (H3DAnimTransform)e.Content);
        var inverse = new Matrix4x4[bones.Count];
        var world = new Matrix4x4[bones.Count];
        var skin = new Matrix4x4[bones.Count];
        for (int i = 0; i < bones.Count; i++)
            Matrix4x4.Invert(bones[i].GetWorldTransform(bones), out inverse[i]);

        var joints = new List<int>();
        var poses = new List<Func<Vector3>>();
        var uv = new List<short>();
        var ids = new List<ushort>();
        var batches = new List<int>();
        var pixels = new List<ushort>();
        foreach (var group in model.Meshes.GroupBy(m => model.Materials[m.MaterialIndex].Texture0Name))
        {
            var texture = textures[group.Key];
            int w = texture.Width / 2, h = texture.Height / 2;
            batches.AddRange(new [] { ids.Count, pixels.Count, w, h });
            var rgba = texture.ToRGBA();
            for (int y = 0; y < h; y++)
            for (int x = 0; x < w; x++)
            {
                int k = (y * 2 * texture.Width + x * 2) * 4;
                pixels.Add((ushort)(rgba[k+3] < 100 ? 0 : 32768 | rgba[k] >> 3 | (rgba[k+1] >> 3) << 5 | (rgba[k+2] >> 3) << 10));
            }
            foreach (var mesh in group)
            foreach (var sub in mesh.SubMeshes)
            {
                var vertices = mesh.GetVertices();
                var tex = model.Materials[mesh.MaterialIndex].MaterialParams.TextureCoords[0].GetTransform();
                var seen = new Dictionary<int, ushort>();
                foreach (int id in sub.Indices)
                {
                    if (!seen.ContainsKey(id))
                    {
                        var v = vertices[id];
                        var p = new Vector3(v.Position.X, v.Position.Y, v.Position.Z);
                        seen[id] = checked((ushort)poses.Count);
                        uv.Add((short)Math.Round((v.TexCoord0.X * tex.M11 + tex.M41) * w * 16));
                        uv.Add((short)Math.Round((v.TexCoord0.Y * tex.M22 + tex.M42) * h * 16));
                        joints.Add(sub.BoneIndices[v.Indices[0]]);
                        poses.Add(() => {
                            Vector3 point = Vector3.Zero;
                            float sum = 0;
                            for (int k = 0; k < 4 && v.Weights[k] > 0; k++) {
                                point += Vector3.Transform(p, skin[sub.BoneIndices[v.Indices[k]]]) * v.Weights[k];
                                sum += v.Weights[k];
                            }
                            return sum > 0 ? point / sum : Vector3.Transform(p, skin[sub.BoneIndices[0]]);
                        });
                    }
                    ids.Add(seen[id]);
                }
            }
        }
        var points = new List<Vector3>();
        var used = joints.Distinct().OrderBy(i => i).ToList();
        var first = new Matrix4x4[bones.Count];
        var rig = new BinaryWriter(File.Create("rig.bin"));
        rig.Write(used.Count);
        foreach (var j in joints) rig.Write((byte)used.IndexOf(j));
        for (int f = 0; f < idle.FramesCount; f += 2)
        {
            for (int i = 0; i < bones.Count; i++)
            {
                var bone = bones[i];
                var r = bone.Rotation;
                var t = bone.Translation;
                var s = bone.Scale;
                if (curves.TryGetValue(bone.Name, out var a))
                {
                    r = new Vector3(Sample(a.RotationX,f,r.X), Sample(a.RotationY,f,r.Y), Sample(a.RotationZ,f,r.Z));
                    t = new Vector3(Sample(a.TranslationX,f,t.X), Sample(a.TranslationY,f,t.Y), Sample(a.TranslationZ,f,t.Z));
                    s = new Vector3(Sample(a.ScaleX,f,s.X), Sample(a.ScaleY,f,s.Y), Sample(a.ScaleZ,f,s.Z));
                }
                world[i] = Matrix4x4.CreateScale(s) * Matrix4x4.CreateRotationX(r.X) *
                    Matrix4x4.CreateRotationY(r.Y) * Matrix4x4.CreateRotationZ(r.Z) * Matrix4x4.CreateTranslation(t);
                if (bone.ParentIndex >= 0) world[i] *= world[bone.ParentIndex];
                skin[i] = inverse[i] * world[i];
            }
            points.AddRange(poses.Select(p => p()));
            // HOME Menu uses rigid joints. Move the posed mesh relative to its first frame.
            foreach (int j in used) {
                if (f == 0) Matrix4x4.Invert(world[j], out first[j]);
                var m = first[j] * world[j];
                foreach (float x in new [] { m.M11,m.M21,m.M31,m.M41, m.M12,m.M22,m.M32,m.M42,
                                             m.M13,m.M23,m.M33,m.M43 }) rig.Write(x);
            }
        }
        var min = points.Aggregate(Vector3.Min);
        var max = points.Aggregate(Vector3.Max);
        var center = (min + max) * 0.5f;
        float scale = 20700 / (max.Y - min.Y);
        rig.Write(center.X); rig.Write(center.Y); rig.Write(center.Z);
        rig.Write(scale);
        rig.Dispose();
        Simplify(ids, batches, points);
        Console.WriteLine("Celebi {0} vertices, {1} indices, {2} pixels, {3} to {4}", poses.Count, ids.Count, pixels.Count, min, max);
        using (var w = new BinaryWriter(File.Create("celebi.bin")))
        {
            w.Write(poses.Count);
            w.Write(ids.Count);
            w.Write(pixels.Count);
            w.Write(points.Count / poses.Count);
            foreach (var n in batches) w.Write(n);
            foreach (var c in pixels) w.Write(c);
            foreach (var i in ids) w.Write(i);
            foreach (var u in uv) w.Write(u);
            foreach (var p in points)
            {
                var v = (p - center) * scale;
                w.Write(checked((short)v.X));
                w.Write(checked((short)v.Y));
                w.Write(checked((short)v.Z));
            }
        }
    }
}
