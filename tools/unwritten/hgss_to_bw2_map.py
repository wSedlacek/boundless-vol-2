#!/usr/bin/env python3
"""Clean-room, deterministic Gen 4 (HGSS / Heartfelt-Gold) -> Gen 5 (BW2) map converter.

Converts HGSS map chunk assets (`.nsbmd` + `.per` + `.bdhc` + `.nsbtx`) into
ROM-accurate Gen 5 BW2 `"WB"` map chunks (`a/0/0/8`), verifies external texture
and palette bindings against area `.nsbtx` banks (`a/0/1/4`), and audits Base
BB2 zone entities (`a/1/2/6`: warps, NPC actors, triggers, BG interactions) for
walkability, warp-tile, and vertical elevation drift.

BW2 `"WB"` chunk layout (verified against pokebw2 `map_chunk_wb.c` & `map_chunk_height.c`):
  - Header (20 bytes):
      u16 magic         = b"WB"
      u16 sectionCount  = 3
      u32 modelOffset   = 20 (aligned)
      u32 terrainOffset = end of BMD0 (4-byte aligned)
      u32 propsOffset   = end of sec1 (4-byte aligned)
      u32 endOffset     = end of props (total chunk length)
  - Section 0: `BMD0` containing `MDL0` only (external textures live in `a/0/1/4`).
  - Section 1 (`sec1`, 8,196 bytes for flat/plane chunks):
      u16 width = 32, u16 height = 32
      1024 * 8-byte `MapHeightTile` records:
        u16 shape_slope = (shape & 3) | (slope_idx << 2)
        u16 offset_idx  = index into BW2's 1,285-entry `MAP_HEIGHT_OFFSET_TABLE`
        u32 flags       = (tile_type & 0x7FFFFFFF) | (diagonal << 31)
          where tile_type = (tile_flags << 16) | tile_class
  - Section 2 (`props`): u32 count + count * 16-byte `FieldPropSourceInfo`.
"""
from __future__ import annotations

import argparse
import base64
import bisect
import json
import statistics
import struct
import sys
import zlib
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Iterable, Sequence

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

CHUNK_TILES = 32
CHUNK_TILE_COUNT = CHUNK_TILES * CHUNK_TILES
TILE_WORLD_SIZE = 16.0
BW2_SEC1_SIZE = 4 + CHUNK_TILE_COUNT * 8  # 8,196 bytes
HGSS_PER_SIZE = CHUNK_TILE_COUNT * 2  # 2,048 bytes
HGSS_BLD_RECORD_SIZE = 48

# BW2 tile flag bits (from pokebw2 `include/field/map/map_attribute.h`)
BW2_FLAG_COLLISION = 0x0001
BW2_FLAG_WATER = 0x0002
BW2_FLAG_ENCOUNTER = 0x0004
BW2_FLAG_FOOTPRINTS = 0x0008
BW2_FLAG_WATER_FX = 0x0010
BW2_FLAG_GRASS_FX = 0x0020
BW2_FLAG_REFLECT = 0x0040
BW2_FLAG_GROUND = 0x0080

# Exact BW2 ROM terrain tables from pokebw2 `src/field/map/map_chunk_height.c`:
#   - 317 fx16 (nx, ny, -nz) normal triples (`MAP_HEIGHT_SLOPE_TABLE`)
#   - 1,285 fx32 plane distance offsets (`MAP_HEIGHT_OFFSET_TABLE`)
_BW2_SLOPES_B85 = (
    "c-k#hU1$_n6ux)v%<g74J14bkXw{~*p$31FBK9RFTB$ZZSPZcNLGZyEqEInJeb|%)DG{|`k(7!?A`"
    "(QXHEoFa(5MeJUCE23G>L?$Z8TPpy4W+5-R%Et@0WE3&VKuybI(2Z{M-@3BOzweJ8dC`sagqfl8&nF"
    "-T=L;&dNLV*bw^JY1jB`{IC(CIW&^koxBzt%8t0R0U<^b%^@Mcv|7z!Ft7nP8yIm*NQi1ROf3xmz%"
    "2})GwH4jg-`iv=g$Og<xcs4C(D7sG?~zLWxzC<&~|061+mKwr^a833Epb_Hyp^FHnc<8RtvvEq^Kx"
    "lF{Mve6p&zKv8nh&=*^@M*FzP_TLQQ%bIRwqjb(Tdb8~noTk`PO*v3ONV;qv(7<srv(bxGImGD}|C"
    "+MkWy7}qixom5S*O6@jKULk_kiVzmT+f4g?Um4&e{(uXZ|jvWs8&vT>-n(e=c!IJ&*@Wn+Y^GVRgO"
    "bVnt4L|<Yf;r#TNdfFEsNVU6G^t7c`{tI6aadcysi(#=p>8#*2awhmH08exglHB_Gi{+VdbCF!~FZ"
    "xy=;f55itO^r!Kmwrn%^Q9sY9h<DnVFza$c#N=}RmC`cc^`;IPKe|oknZRWEs648^Vwa_1T8QnTJ!"
    "LnVv0P<njj9YGOS_YGyuz?$2VXD_78+@fIa!F>@VSq$Z#>**bu3n7x6b*XQO`!`y7Ce)jcKdhd1$l"
    "t`w6wFfxHk=b%~JkI~299s&h7Sc!Js}qT>0B_O$iVh|oRNkdNmhYJfYkeO5eNmE2>_1;_kj{=EsrT"
    "syzYflqW&sh_$ssLMK<Fel8YJ;kWbd(LC|y|tRNvLFf~D_84o%*mC!l5;wru?6Hj&e&^!v3pvk<re"
    ";&HyOVb*7DZHiP&naWygj8pxdLYjF-T<u*+!&S)DNVCQ$L?M$uHx*9FKJBR@iHlrGu4QNqulF;2+d"
    "1?{y?hIv5L%Qtx3tC!1o8Q05k5B4^<6~R~WF8Q-p!L532HFwIh-V#2d@ftoSzw|2kyv7^&uKd_r&M"
    "}R*Flt(tLsW>i^p>*YxV`zDZy|guhgvT!Oj{Ri;M#fcK^IKBgKoLZ=!BCLmow@B)f#)uM#8xYHtKl"
    "M?osfwpQDRY5LNpbmi-LN7(*L$?<vdza@$yjiKB44gVhV+oUb<zZG?Im{dur(!RVuL!qoIxeOAOpM"
    "@^Wh2&^Dcmxw}dL{uLkdk+Y8L5(&UKM~|C<z8nXEz#R)`J9lGb_czLo_|irOw`7lMhJb?MyTuqLJS"
    ">@*n0Go;MC#VXKKdAt=Q?sLoxH4GVuM}Xf~SboMHafn9@CaRYmoQ&<}{Ik4jMjcPvIcz|bNeI5qCI"
    "$@0l^bS}DO%#S`_S^#q_1#Rv8u@vM#shdW(+wI;oR_OY`9{glEZj~{83yz8``FK=kKTD7y9uu33Nr"
    "LogEJQiq7atX~1e_pXzh>~<7k<uA2~Ud*`FUESIsLji8_z_VSm;+{);DNM|I-u2bE2x4Ay~QujJ1B"
    "oDw|<n!B`t$tSaLGKhu^KT2oO>6EG8S8S~=4=jFe2SKgJsQ>j{*$5{ej$>29|=@utRGOqawnWSo2t"
    "yk$ekO@lYe?sr0!w|5EFtn8n%Min+Tu;s}Ij8MgB~z#Dlz(Y_M82X|gb9MSiosViY!LquxrCqCxGN"
    "wJWsBx<qhKrNxFK`+4wb%n*Mi$UOh>)bWVB=<hpiof7IoXb?Y5{Li}gB|Y6wpF8iM}=io3V2"
)

_BW2_OFFSETS_B85 = (
    "c-j?L2Xquw8@;o$eNza%7pW0K4NYm0B8W6GfOJGqlp-CZBmqL`U62kziUDcTl`buUG%2B((1NMkXL"
    "o03?*INh=bbmZ=bN2*@7?c~8qirGS?6sU@c&PxTqn`X&3L$YWTcayzH)N^S{W^B$oQ8MiV56z8*w2"
    "+XTmC#rE@gyNK{#UdYGOu60Rl5h+MDp*Ty#FCP~=y#)h;$R@A+u@}y>jr90W7D8Nm<94M%2z~@c<e"
    "6Mtv6{9uwfyz(g6n3l^;QJL+K74CLj9ur8d>J+q`S!j6zs<5DE>h)NrvVikXv}IW-X+F@?rjW+0a?"
    "F=&a#!rrOV0T{UxlQVZ<7r#+yya=%G5Rn~hMCfHGTk+9r`3M(MORA{T5B@6|`+##$Q7F4vfnsIfvn"
    "ossp)FMraQ_ZqnIOylv(8uedv-pSB7F;QoBQ00Rg5;9+eIrbwnzD-k^12;z>_OizUg>fToxH{O3;i"
    "G&USkcd0drffU8<8@^gwt0o$oR_!|7{a;j+rs+fQ%1z1?k!;q1k{C$J-4^D?x@k=xo1=Ea}vF?1Ii7"
    "6NAjZ8D#zHAs$)@%&kstJp}amo-{bg%wfRD-sIR0<ht`fiyh>fMnLcw(D$~V=RFG7oegrwCOZb%jk"
    "vkdf_3d8Q2e<WpZpMk^S?x)Te8Ztk1SXbG-FE}g)e+&q}}&(^JNDP(TJHZEI4-0iYw2|DE3Jx7-_;"
    "?zX^MjOgM1MhPRRhw{lGQxOISC#K>MGLz0|~G%2i7PUF?PCX7Ic2?+C9X(Np1j2Kl>=MP!pJP#VMW"
    "1r5%v0+ZG>8CB3JR|n%$M!i~FUFfYK1TF<$&N39)ARmeqcI9=$bZvixXZ5B$V=%!@7)TkF7<P1Dmi"
    "EX@SD}cl(a%lZABUj0JHHGO=46Yud`fZ^7l6yYpm3HvXhL@w(G32BgBl>8gtHR+!gdOT@3w;FpuvI"
    "vsLxyEMGB;yGQ4<<ywW0dU(lGuNWiWW>$TbQzQKhj(g3+OT{_vHluNRkX@?j{4Me&zjNerb*)!?I{"
    "z(GXM{Pism7)SdHi+rJAPUS>|Cl+YG2G9(pyeQ$mU1AAF*Nmd=6wD_jLyHTsljr*_^aP=kNDartf{"
    "souW27DvvR@RkpH9_#(o`%jJBm7ad~7bT^kT%i_sPkNCGIm-65O#%C3?;tCh1M0&aKoR?2m`FY`*p"
    "Wn3#@bUGhocVr$l|}}6#PEQlVuM`YA;f*v|7G0C=ZtIqn78atxc^;{L*rBy7=pYjz2c-zA@;kY&^X"
    "qFR+kiB`OAzr*f4aq5nmkuESKE;Y|#@AE(p<d<~3hjGh%bo|2Qh<Ep7AuW#wyLW>)s|wyTKqz66@a"
    "ykKhlOZNQm8ROqRV|Z~MC-(KTd$E_dZ;@U0NC>_S(It3lXbTBP;NwpC8CON)yJula1wp3vR~SD!z*"
    "ikKj=2_M({3S-%~N^(bbvDtDqMV0VOFx69lI!8SVQ!KxPKKD&bg>?-24D*><@79Jumwnaq--O05cv"
    "3_}*lNT^}lJyWUOxgp1=;4-Xv)vArJT&2b9<i}kbh79W?iFu-tI!hv*^3+uWV9wGQa;H1+ZI>(9m;"
    "$=S%**rWf#<JBCvM-AsTNz;6<8OKXxsN%42kg^8<>U1-2A+~J;~X&jx}U$yd%&HBhy3b{0liNcu}9"
    "#b;HbibYo2rb9}=n_5PahGbMQ7V{b_ElF%)xRt9+K+l*6rw?|8Rw0sm-K$l^2?duDs+y5-}$Y6>S^"
    "^s`#yY@QhH=U1iu{Q6XY=QHzYO$su8nV0*23-F8fAy(ccqmxBpB{A2#Tfpb-T)Z*q4X>8T<DPAW+_O"
    "y7eGp>qVVxuYRM~yFgfWi|I2#@0vPn)V^TioeHsE&W5D%=Auy3Bq8;`wwZ>`EKe=eKf%;!H*3Qs5H"
    "b8;6CV|#d*lpf+#tB=b+3De#<L|<u9`$Xl;ES(u=!n_L)Ye+>LvpCFMc8zuN!<;)sW1D6gH~gt_l+"
    "c#Lg2Su)6lUg7jk|p+l}%yJ+#lqVS1Pqef+rL^UM#a>bX^BxdfKt1N+kNXwPN-+f?tblSU=l}E~Om"
    "!`MMn?BAxul=cnm}6~ne$Fe}1_9es<KAQjM7#)io!eJp%Hri`=UMzV+HTG~)*xR=k1%$VERg5#ZZe"
    "qzx0rC3wn<zcQY)|h(KflhLmKYSKuq?qIV4t)Egc%IjR%t;RHay#Jc>VU!Nz_2n7OfPVt?>}}d%5@"
    "+o$&L}(4%CUVW7-1;mhBSvjS#iJ+tCC<rx4_7D16mX#@y~MepoZe1xF?P(NV(GNkI4CB_!+(@WC4+"
    "s&x;tUtJ5T`0RK%Md0X_j13D#|I9R?P~at;pmNAafzJ^t$E~;EZpk2P-**aa5Awn(H}4%b!8Y55jw"
    "j7nu$%1N!-QRx!~9u{!$$?Deywt&z}UYn4S2Z3h`dP#w0)#<#DF08-!maK%g@>=8n<T%FVa$D521S"
    "->S`?4nOw2o!>O$$G&vy7u3MN>2I<U<4|8C3oj=zN^V||Q&r?S8U&%fZI!9b0$3*LF@SMC?O6Qq|z"
    "}Z@YhbI8>w}AGE5*B>v<j(S8j((u=Uez!!uMIHsg~BC5Yo|p^h)vem?<XUMh<%tn5UAO~j<#bhSoN"
    "V!sh^MYf3jjsW`N1hT%5Vu&06^?Ph<zV_G~d*Cx@wb^6`u05T|u<vsu*;$0c|;s*RT&1{tvY-yoF`"
    "Q04Cst8Fu)+(R2am=R>dULl?zV8Plk0sh%8!0)~=qj0+e9X^gkpPnXcd@12o6B8bdx8qc-74d7V*s"
    ";ru%WHwrPYu|6#e^1r$!I3{Zu2+?j!f~geH$A#Op{Ump#v#BT`V5pVZB)%el6-7xUA?G@8>ar%OCd"
    "y*>)_sBTjHvyoCEN4HytBBdxB4M#6_Jl#G~nEDE{DLTq!<f|GNtxE~?o$Fn}J7-7S;6gx&0>6|R~d"
    "wZPlEPZ_3m@It58wu0n99T&+w$lVpvIVZg8c)m$ux3n<^UefVxZBTtLOYjzDkJw72}v0Sl#v}s&9|"
    "cYQ47-6h1g?kh@mwhrp?eer<=yXEd?)hwWDE<jBY6kXYI4%WRej_5<`p;{k_^Ko-O+BmEFfig=YLR"
    "&`VFBAU*#8jrS|;W)OP2Kg6?LgWP&I%&m=l{Qge~o#Tv{^R>c}4gc?bt>EV-Bt%%D_SG2sfyN0LGM"
    "3t{=+!I&?dd>IF^>}KnAj%3wZ;g1WR1l4!XGX_9f9|k+VFI)0TWak65~R=6RWUnh6CLUW~3m%bm0*"
    "f_IC0{k%t|hO6b$ohDS*TTpklC)|Af*DMcKdlh4?cLN<{KIVZQ6%e(veTLTYsgC1_2=3}3JPM&Y*="
    "T3pC-K`6mm*{1U^g@1f)5-smT}-L2&?&U?dQCT<pZ76#wU1Y(DI9yz!zw>}IAySxuihC@;k<`S-uE"
    ")PmjOe31~i)O<@Rb`J}E7*6EL7ds+Tj$d)c*>jF&+J>aFl{aVal1ekP-eDzGQGyW&Vc%lUy@Zs4C;"
    "0wcBjY`n^dxP>7$erUzDk#^LtsPdC)W-Ps`b7$W$ch+{ZYY9K+1Z8aUno(Wkk}7|M`PW`Qe-IjVcb"
    "kt-tC>)zkqP%)f|DAXFx4k&h4*coVZo)tZeA3bWL6y;swc{LaFiUm4PYG~S0@UMNDOd9BAG2Rj8j#"
    "ZTgk(_VjV?ZozK2=vuwVL@%`LP{n*WIOT8RE(8KYa-2AY<iw7g^i0J4hTc~t91deirw`uO;+%ryA9"
    "%w?BA|p~$jkqKHR>FH?KOcHnwxNfU+j&{<D-Ux*UM4p*VB!=BqyGio#d_IG_~4VJt!Nn&f&1|?Zug"
    "ZjR%DvG^Q`!>rURblc03-WvU4Q~8O_PsRVDQPoYc}Iu~YcO7UM(w{k6z53^P<e0<)HAocyiIQc(sx"
    "&CzKpuQ4sjg54KXmXHl_hBY1??Z5(&tHvgo5t-@Zf6ani{D|y4Cd9-0h4(z|<7|<+rYBi3G!%u3&B"
    "FXT$%aLZBXR$#my^pxp~{+)=+RSQ;*SdN9P+bf)c^-B2r_R=2}F&v;6OW}?fxM5Ob;<OGsJDH!yJ$"
    "w;E6gRuG$^u^m;(TkTA0$V_kBPZ>}5QUL($?s+XHY_Uhjuz=KX7ZyJMa)Kld_kBo9R&G_#R(LV?LO"
    "t@o4!axf$MK-$7Sw@9k5=KqXnf{FttA|_A<u3XBBjK?&3k*0d7}-(h`!#hot*3E@$BOG!BawDOM)#"
    "H>ejxJ4!J|4S^$+pCa{;bAAYp~T(&hasEmwS;xW|YGnHH277J(B2!*=nW+MFo#j*Y^b3U<8LAsQ#g"
    "Md6oUg<sgF^6FLc*hU{;PxZ1%3ylNE7_qf`1fJ}4z;(!g=M99GiM^MEXW1q8v)x&Zqc@TpANcvUug"
    "WvR8&#?-dat*}sICf!l_cx^Y((a26AF5maejgkuWP&5Js`Z`;2;OgF~S-x&Neq1F)c0F+OQ<#8<F_"
    "DO_1KO@LPonCu|QeX-be;dIai99`+DAQL3WQj^+ZlBT48Q7xgvc%{igvu{w803%_a8`Tal{JI~5^b"
    "VcaHmJkPR(%HG2${mLSJhf87g{8s^3SM1qG@;`eAIl2-yC(>rm@YIUq;bI+g{};hhfez0qnS!itiY"
    "$pPw8*Myj97JF11XUw9U`Qb-X-!Tw$H>R8BrFLx1Py2q};4jUKAPyX+G@a41cqBTZ+tr166A2FJy3"
    "ktsUsi0`YyR{SZxUyv2PFM8Ycx1W`b3V%53=Mphn<Pet&-<fO(@mrIJXFGbhKWxFfCRQZsLT4@uzi"
    ">oG197ctGMu93<JKMy5H-_kTd~6Ip{7evR109#C<RQoSTD?1;(CNrWmU7r{RW*IY73845avg+&eBGm"
    "+2Wr0slxY)dDCnI)`<C(YQh$ipG9&|<oO^UEDG`)fpcAqZXq+$C6V(zW(*UV`&pJ5@c}bF6#sqG=H"
    ";_8UY<92IoRRl5Ruz<Z4vyiAOcs@%=r6+2_G)D;z-DfQK#LU`B?1F2T>^1shErAIQi&k1PtAxu%o("
    "@%PPB>_^p#O+ZD6kl@M17u3a@-#-2he9xF1wxEo+(Ns*<RxcPgY$n@odJki?6Jr0GA9)329B)jD+e"
    "Dar%MHk7>!ePc7BDV;i@w7oSB9j6fdo9S<yF;vcG03L^J9kb8S^8*@E0+qtK2^ev0TO!b19}b(GJl"
    "QAau%HpqryyR0(|Nc9xclX2=9ENy&WYp&G>4KSo0+dmS1!ra0ke(Vn^We|NFI=wbn&q&9G>w6{69{"
    "AA!wXA`$vn;kWY@mZ}zk7qK>Up5^3|TtB<qEMnejC(D;B=D{S9cZP+zd1ioz2U@YDBCxA%fc-lwoP"
    "5lNK|>w*da)hPSGyP^74ss5##xI69~W_3p@+k0!{TJoU$o-3UJ{SymK0v7G>Y{Sknh;gUwHDtmBl;"
    "e2tJc#<QVSpqWmWl78G$=Ofj<`X-w!E=C7w^Y!_N{eTSD*#_Jp|H0p2$dAXhuV+23WOb$@WvSZSEJ"
    "6wr=9u;e9KEQ_iTl{RFVMec|4y-*FfhDISG1hFy5Wkb3DFI%%Uc|qjx@bCJz)(?pZ@P?Yb4ww0p5U"
    "MrI`^y>{We3w<MTSp&iC-kYGI~MHQ+bFEB^x+Oc$;"
)


def _decode_bw2_tables() -> tuple[tuple[tuple[int, int, int], ...], tuple[int, ...]]:
    s_raw = zlib.decompress(base64.b85decode(_BW2_SLOPES_B85))
    o_raw = zlib.decompress(base64.b85decode(_BW2_OFFSETS_B85))
    sv = struct.unpack(f"<{len(s_raw) // 2}h", s_raw)
    slopes = tuple((sv[i], sv[i + 1], sv[i + 2]) for i in range(0, len(sv), 3))
    offsets = struct.unpack(f"<{len(o_raw) // 4}i", o_raw)
    return slopes, offsets


BW2_SLOPE_TABLE, BW2_OFFSET_TABLE = _decode_bw2_tables()
# Precomputed normalized BW2 normals (note FieldChunkAccessor_GetTerrainCore negates z)
_BW2_NORMALS_FLOAT: tuple[tuple[float, float, float], ...] = tuple(
    (sx / 4096.0, sy / 4096.0, -sz / 4096.0) for sx, sy, sz in BW2_SLOPE_TABLE
)
_BW2_OFFSETS_SORTED: list[tuple[int, int]] = sorted(
    (val, idx) for idx, val in enumerate(BW2_OFFSET_TABLE)
)
_BW2_OFFSET_KEYS: list[int] = [val for val, _ in _BW2_OFFSETS_SORTED]


@dataclass(frozen=True)
class BdhcSample:
    """Sampled terrain plane at a tile center in BW2 world coordinates."""

    y_world: float
    nx: float = 0.0
    ny: float = 1.0
    nz: float = 0.0
    found: bool = True


@dataclass(frozen=True)
class BldRecord:
    """One 48-byte HGSS external building placement record (`.bld`)."""

    model_id: int
    x: float
    y: float
    z: float
    rx: int
    ry: int
    rz: int
    sx: float
    sy: float
    sz: float


@dataclass(frozen=True)
class TextureVerificationResult:
    ok: bool
    required_textures: list[str]
    required_palettes: list[str]
    missing_textures: list[str]
    missing_palettes: list[str]
    available_textures: list[str]
    available_palettes: list[str]


@dataclass(frozen=True)
class EntityDrift:
    kind: str
    index: int
    local_x: int
    local_z: int
    global_x: int
    global_z: int
    severity: str  # "critical" | "warning" | "info"
    reason: str
    base_tile_type: int
    new_tile_type: int
    expected_y: float | None = None
    new_y: float | None = None


@dataclass(frozen=True)
class EntityAuditReport:
    chunk_origin_x: int
    chunk_origin_z: int
    checked_bg: int
    checked_npcs: int
    checked_warps: int
    checked_triggers: int
    critical_count: int
    warning_count: int
    info_count: int
    median_y_delta: float
    collision_match_pct: float
    drifts: list[EntityDrift]


# ---------------------------------------------------------------------------
# HGSS .per / .bdhc / .bld / .pdsmap / .mtx parsers
# ---------------------------------------------------------------------------


def parse_hgss_per(raw: bytes) -> list[list[tuple[int, int]]]:
    """Parse a 2,048-byte HGSS `.per` file into a 32x32 `[z][x]` grid of `(behavior, collision)`."""
    if len(raw) != HGSS_PER_SIZE:
        raise ValueError(
            f"Invalid HGSS .per size: expected {HGSS_PER_SIZE} bytes, got {len(raw)}"
        )
    grid: list[list[tuple[int, int]]] = []
    for z in range(CHUNK_TILES):
        row: list[tuple[int, int]] = []
        base = z * CHUNK_TILES * 2
        for x in range(CHUNK_TILES):
            off = base + x * 2
            row.append((raw[off], raw[off + 1]))
        grid.append(row)
    return grid


def _flat_height_grid(y_world: float = 0.0) -> list[list[BdhcSample]]:
    sample = BdhcSample(y_world=y_world, nx=0.0, ny=1.0, nz=0.0, found=False)
    return [[sample for _ in range(CHUNK_TILES)] for _ in range(CHUNK_TILES)]


def parse_hgss_bdhc(raw: bytes, *, lowest: bool = False, first_plate: int = 0) -> list[list[BdhcSample]]:
    """Parse an HGSS `.bdhc` height-plate file into a 32x32 `[z][x]` grid of `BdhcSample`.

    HGSS BDHC layout (all 448 Heartfelt-Gold files verified exact):
      Header (16 bytes): `4s` "BDHC", `6H` `(n_pts, n_slopes, n_consts, n_plates, n_stripes, n_idx)`
      - Points: `n_pts * 8B` (`<ii`, Q16.16 tile coords in `[-16, +16]`)
      - Slopes: `n_slopes * 12B` (`<iii`, fx32 `(nx, ny, nz)`, `0x1000 == 1.0`)
      - Constants: `n_consts * 4B` (`<i`, Q16.16 plane constant `d` in `nx*x + ny*y + nz*z + d = 0`)
      - Plates: `n_plates * 8B` (`<4H`: `pt1_idx, pt2_idx, slope_idx, const_idx`)
      - Stripes: `n_stripes * 8B` (`<iHH`: `max_z` Q16.16, `plate_count`, `first_index`)
      - Plate indices: `n_idx * 2B` (`<H`)

    Falls back gracefully to a flat `y = 0.0` grid when `raw` is empty, lacks the
    `BDHC` magic, or has zero plates.
    """
    if not raw or len(raw) < 16 or raw[:4] != b"BDHC":
        return _flat_height_grid(0.0)

    _, n_pts, n_slopes, n_consts, n_plates, n_stripes, n_idx = struct.unpack_from(
        "<4s6H", raw, 0
    )
    if n_plates == 0 or n_pts == 0 or n_slopes == 0 or n_consts == 0:
        return _flat_height_grid(0.0)

    expected_hgss = (
        16
        + 8 * n_pts
        + 12 * n_slopes
        + 4 * n_consts
        + 8 * n_plates
        + 8 * n_stripes
        + 2 * n_idx
    )
    if len(raw) < expected_hgss:
        # Graceful fallback for truncated or non-HGSS/flat BDHC blobs
        return _flat_height_grid(0.0)

    off = 16
    pts = [
        (x / 65536.0, z / 65536.0)
        for x, z in (
            struct.unpack_from("<ii", raw, off + 8 * i) for i in range(n_pts)
        )
    ]
    off += 8 * n_pts

    slopes = [
        (a / 4096.0, b / 4096.0, c / 4096.0)
        for a, b, c in (
            struct.unpack_from("<iii", raw, off + 12 * i) for i in range(n_slopes)
        )
    ]
    off += 12 * n_slopes

    consts = [
        struct.unpack_from("<i", raw, off + 4 * i)[0] / 65536.0
        for i in range(n_consts)
    ]
    off += 4 * n_consts

    plates = [
        struct.unpack_from("<4H", raw, off + 8 * i) for i in range(n_plates)
    ]
    off += 8 * n_plates

    stripes = [
        (mz / 65536.0, cnt, first)
        for mz, cnt, first in (
            struct.unpack_from("<iHH", raw, off + 8 * i) for i in range(n_stripes)
        )
    ]
    off += 8 * n_stripes

    idxs = struct.unpack_from(f"<{n_idx}H", raw, off) if n_idx else ()

    # Precompute plate bounds & plane parameters for fast deterministic sampling.
    plate_records: list[tuple[float, float, float, float, float, float, float, float]] = []
    for p1, p2, si, ci in plates:
        if p1 >= n_pts or p2 >= n_pts or si >= n_slopes or ci >= n_consts:
            plate_records.append((0.0, -1.0, 0.0, -1.0, 0.0, 1.0, 0.0, 0.0))
            continue
        x1, z1 = pts[p1]
        x2, z2 = pts[p2]
        nx, ny, nz = slopes[si]
        d = consts[ci]
        plate_records.append(
            (min(x1, x2), max(x1, x2), min(z1, z2), max(z1, z2), nx, ny, nz, d)
        )

    def _eval_plates(x: float, z: float, candidate_indices: Iterable[int]) -> BdhcSample | None:
        eps = 1e-6
        best = None
        for pi in candidate_indices:
            if not first_plate <= pi < len(plate_records):
                continue
            xmin, xmax, zmin, zmax, nx, ny, nz, d = plate_records[pi]
            if (xmin - eps) <= x <= (xmax + eps) and (zmin - eps) <= z <= (zmax + eps):
                if abs(ny) > 1e-6:
                    y_tiles = -(nx * x + nz * z + d) / ny
                else:
                    y_tiles = 0.0
                sample = BdhcSample(
                    y_world=y_tiles * TILE_WORLD_SIZE,
                    nx=nx,
                    ny=ny,
                    nz=nz,
                    found=True,
                )
                if not lowest:
                    return sample
                if best is None or sample.y_world < best.y_world:
                    best = sample
        return best

    grid: list[list[BdhcSample]] = []
    all_plate_indices = range(len(plate_records))
    for tz in range(CHUNK_TILES):
        z = tz - 15.5
        stripe_candidates: list[int] | None = None
        for max_z, cnt, first in stripes:
            if z <= max_z + 1e-6:
                end = min(first + cnt, len(idxs))
                stripe_candidates = list(idxs[first:end])
                break
        row: list[BdhcSample] = []
        for tx in range(CHUNK_TILES):
            x = tx - 15.5
            hit = (
                _eval_plates(x, z, stripe_candidates)
                if stripe_candidates is not None
                else None
            )
            if hit is None:
                hit = _eval_plates(x, z, all_plate_indices)
            if hit is None:
                hit = BdhcSample(y_world=0.0, nx=0.0, ny=1.0, nz=0.0, found=False)
            row.append(hit)
        grid.append(row)
    return grid


def parse_hgss_bld(raw: bytes) -> list[BldRecord]:
    """Parse an HGSS `.bld` external building placement file (48 bytes per record)."""
    if not raw:
        return []
    if len(raw) % HGSS_BLD_RECORD_SIZE != 0:
        raise ValueError(
            f"Invalid HGSS .bld size {len(raw)} (not a multiple of {HGSS_BLD_RECORD_SIZE})"
        )
    out: list[BldRecord] = []
    for off in range(0, len(raw), HGSS_BLD_RECORD_SIZE):
        mid, x, y, z, rx, ry, rz, sx, sy, sz, _, _ = struct.unpack_from(
            "<IiiiIIIiiiII", raw, off
        )
        out.append(
            BldRecord(
                model_id=mid,
                x=x / 65536.0,
                y=y / 65536.0,
                z=z / 65536.0,
                rx=rx,
                ry=ry,
                rz=rz,
                sx=sx / 4096.0,
                sy=sy / 4096.0,
                sz=sz / 4096.0,
            )
        )
    return out


def parse_pdsmap_areas(pdsmap_path: Path) -> dict[tuple[int, int], int]:
    """Extract `(chunk_x, chunk_y) -> area_index` from a Pokemon DS Map Studio `.pdsmap`."""
    areas: dict[tuple[int, int], int] = {}
    lines = pdsmap_path.read_text(errors="replace").splitlines()
    i = 0
    n = len(lines)
    while i < n:
        if lines[i] == "mapstart" and i + 1 < n:
            parts = lines[i + 1].split()
            if len(parts) == 2:
                cx, cy = int(parts[0]), int(parts[1])
                for j in range(i + 2, min(i + 10, n)):
                    if lines[j] == "areaindex" and j + 1 < n:
                        areas[(cx, cy)] = int(lines[j + 1])
                        break
        i += 1
    return areas


def parse_hgss_matrix(mtx_path: Path) -> dict:
    """Parse an HGSS `.mtx` matrix file (e.g. `Data/Matrices/Matrix 0.mtx`)."""
    return parse_gen4_matrix(mtx_path.read_bytes())


def parse_gen4_matrix(raw: bytes) -> dict:
    mw, mh, has_headers, has_heights, name_len = struct.unpack_from("<BBBBB", raw, 0)
    name = raw[5 : 5 + name_len].decode("ascii", errors="replace")
    off = 5 + name_len
    ncell = mw * mh
    headers = list(struct.unpack_from(f"<{ncell}H", raw, off)) if has_headers else None
    if has_headers:
        off += 2 * ncell
    heights = list(struct.unpack_from(f"<{ncell}B", raw, off)) if has_heights else None
    if has_heights:
        off += ncell
    map_ids = list(struct.unpack_from(f"<{ncell}H", raw, off))
    return {
        "width": mw,
        "height": mh,
        "name": name,
        "has_headers": bool(has_headers),
        "has_heights": bool(has_heights),
        "headers": headers,
        "heights": heights,
        "map_ids": map_ids,
    }


# ---------------------------------------------------------------------------
# HGSS -> BW2 tile-behavior & terrain translation
# ---------------------------------------------------------------------------

# Calibrated empirically against Base BB2's Johto chunks (`a/0/0/8`) and `map_attribute.h`.
# Keyed by HGSS behavior byte when walkable; collision bit (0x80) is handled explicitly.
HGSS_TO_BW2_TILE_TYPE: dict[int, int] = {
    0x00: 0x00800000,  # Normal walkable floor (refined by collision footstep nibble)
    0x02: 0x00240004,  # Tall grass (TILE_CLASS_GRASS, ENCOUNTER | GRASS_FX)
    0x03: 0x00240008,  # Really tall grass (TILE_CLASS_REALLY_TALL_GRASS)
    0x06: 0x00810001,  # Headbutt tree / solid tree obstacle
    0x08: 0x0084000A,  # Cave encounter floor (TILE_CLASS_CAVE, ENCOUNTER | GROUND)
    0x10: 0x0056003D,  # Pond / still river water (TILE_CLASS_STILL_WATER)
    0x11: 0x0013003F,  # Whirlpool (blocked surf water)
    0x13: 0x00130040,  # Waterfall (TILE_CLASS_WATERFALL)
    0x15: 0x0016003F,  # Ocean / sea surf water (TILE_CLASS_WATER)
    0x16: 0x00100017,  # Shallow puddle / splash water (TILE_CLASS_SPLASH_WATER)
    0x17: 0x00100017,  # Shallow splash water (TILE_CLASS_SPLASH_WATER)
    0x20: 0x00800018,  # Sliding ice (TILE_CLASS_ICE)
    0x21: 0x00880019,  # Beach sand with footprints (TILE_CLASS_BEACH_SAND)
    0x22: 0x0040001C,  # Deep mud / swamp (TILE_CLASS_SWAMP)
    0x29: 0x0040001C,  # Marsh / swamp
    0x2E: 0x0008000E,  # Snow (TILE_CLASS_SNOW)
    0x38: 0x00010072,  # Ledge RIGHT (TILE_CLASS_LEDGE_RIGHT)
    0x39: 0x00010073,  # Ledge LEFT (TILE_CLASS_LEDGE_LEFT)
    0x3A: 0x00010074,  # Ledge UP (TILE_CLASS_LEDGE_UP)
    0x3B: 0x00010075,  # Ledge DOWN (TILE_CLASS_LEDGE_DOWN)
    0x3C: 0x00800000,  # Cave ladder/staircase up (walkable unless 0x80 set)
    0x3D: 0x00800000,  # Cave ladder/staircase down (walkable unless 0x80 set)
    0x3E: 0x00800000,  # Cave ladder/pitfall warp (walkable unless 0x80 set)
    0x4B: 0x0081004B,  # Rock Climb vertical
    0x4C: 0x0081004C,  # Rock Climb horizontal
    0x5E: 0x00800000,  # Stairs east/west (walkable)
    0x5F: 0x00800000,  # Stairs east/west (walkable)
    0x62: 0x00800000,  # Warp stair / mat (walkable)
    0x63: 0x00800000,  # Warp stair / mat (walkable)
    0x65: 0x00810000,  # Cave exit wall warp (blocked warp-into)
    0x69: 0x00810001,  # Door warp (blocked warp-into)
    0x6C: 0x0080001F,  # Doorstep / outdoor warp mat
    0x6D: 0x0080001F,  # Outdoor warp mat / stair landing
    0x6E: 0x0080001F,  # Cave entrance / stair warp
    0x6F: 0x0084000A,  # Cave stair warp on cave floor
    0x70: 0x00800000,  # Bridge / overpass entry
    0x71: 0x00800000,  # Bridge / overpass body
    0x72: 0x00800000,  # Bridge over water
    0x73: 0x00800020,  # Wooden bridge (TILE_CLASS_BRIDGE)
    0x80: 0x000100D4,  # Counter / interactive furniture
}

# HGSS behaviors whose collision bit is intrinsic to the special BW2 tile class
# (e.g. ledges, waterfalls, whirlpools, rock climb, doors, cave exit walls).
_INTRINSIC_COLLISION_BEHAVIORS = frozenset(
    {0x06, 0x11, 0x13, 0x38, 0x39, 0x3A, 0x3B, 0x4B, 0x4C, 0x65, 0x69, 0x80}
)


def translate_hgss_tile(behavior: int, collision: int) -> int:
    """Translate a single HGSS `(behavior, collision)` pair into a BW2 31-bit `tileType`."""
    blocked = bool(collision & 0x80)
    surface = collision & 0x7F

    if behavior in _INTRINSIC_COLLISION_BEHAVIORS:
        return HGSS_TO_BW2_TILE_TYPE[behavior]

    if behavior == 0x00:
        if blocked:
            return 0x00810001
        if surface == 0x04 or surface == 0x06:
            return 0x0080001F  # Short grass / outdoor walkable ground
        if surface == 0x05:
            return 0x00880019  # Beach sand
        if surface == 0x0D:
            return 0x00800020  # Wooden bridge / dock
        return 0x00800000

    if behavior in (0x10, 0x15):
        if blocked:
            return 0x0013003F if behavior == 0x15 else 0x00810001
        return HGSS_TO_BW2_TILE_TYPE[behavior]

    if behavior == 0x17 and surface == 0x05 and not blocked:
        return 0x00880019  # Sandy shore edge

    if behavior in (0x3C, 0x3D, 0x3E, 0x5E, 0x5F):
        if blocked:
            return 0x00810001
        if surface == 0x0A:
            return 0x0084000A  # Cave ladder/staircase on cave floor
        return 0x00800000

    if behavior in (0x6E, 0x6F):
        if blocked:
            return 0x00810000
        if surface == 0x0A:
            return 0x0084000A
        if surface == 0x06 or surface == 0x04:
            return 0x0080001F
        return 0x00800000

    if behavior in (0x70, 0x71, 0x72, 0x73):
        if blocked:
            return 0x00810001
        if surface == 0x0D:
            return 0x00800020
        return 0x00800000

    base = HGSS_TO_BW2_TILE_TYPE.get(behavior)
    if base is not None:
        if blocked:
            return base | (BW2_FLAG_COLLISION << 16)
        return base

    return 0x00810001 if blocked else 0x00800000


def _nearest_bw2_offset_idx(target_fx32: int) -> int:
    pos = bisect.bisect_left(_BW2_OFFSET_KEYS, target_fx32)
    if pos == 0:
        return _BW2_OFFSETS_SORTED[0][1]
    if pos >= len(_BW2_OFFSET_KEYS):
        return _BW2_OFFSETS_SORTED[-1][1]
    lo_val, lo_idx = _BW2_OFFSETS_SORTED[pos - 1]
    hi_val, hi_idx = _BW2_OFFSETS_SORTED[pos]
    return lo_idx if (target_fx32 - lo_val) <= (hi_val - target_fx32) else hi_idx


def _nearest_bw2_slope_idx(nx: float, ny: float, nz: float) -> int:
    if abs(nx) < 1e-4 and abs(nz) < 1e-4:
        return 0
    best_i = 0
    best_d2 = float("inf")
    for idx, (bnx, bny, bnz) in enumerate(_BW2_NORMALS_FLOAT):
        d2 = (bnx - nx) ** 2 + (bny - ny) ** 2 + (bnz - nz) ** 2
        if d2 < best_d2:
            best_d2 = d2
            best_i = idx
    return best_i


def quantize_bw2_height_plane(
    tx: int,
    tz: int,
    y_world: float,
    nx: float = 0.0,
    ny: float = 1.0,
    nz: float = 0.0,
    *,
    max_slope_error: float = 2.0,
) -> tuple[int, int]:
    """Quantize a tile's plane `(y_world, nx, ny, nz)` into `(slope_idx, offset_idx)`."""
    px = (tx - 15.5) * TILE_WORLD_SIZE
    pz = (tz - 15.5) * TILE_WORLD_SIZE

    slope_idx = _nearest_bw2_slope_idx(nx, ny, nz)
    bnx, bny, bnz = _BW2_NORMALS_FLOAT[slope_idx]
    if abs(bny) < 1e-6:
        slope_idx = 0
        bnx, bny, bnz = _BW2_NORMALS_FLOAT[0]

    target_off = -round((bny * y_world + bnx * px + bnz * pz) * 4096.0)
    offset_idx = _nearest_bw2_offset_idx(target_off)

    if slope_idx != 0:
        actual_off = BW2_OFFSET_TABLE[offset_idx] / 4096.0
        sampled_y = -(actual_off + bnx * px + bnz * pz) / bny
        if abs(sampled_y - y_world) > max_slope_error:
            # Fall back to flat tile at y_world when BW2's shared offset table lacks this slope offset
            slope_idx = 0
            _, flat_ny, _ = _BW2_NORMALS_FLOAT[0]
            offset_idx = _nearest_bw2_offset_idx(-round(flat_ny * y_world * 4096.0))

    return slope_idx, offset_idx


def translate_per_to_bw2_sec1(
    per_grid: Sequence[Sequence[tuple[int, int]]],
    height_grid: Sequence[Sequence[BdhcSample | float]] | None = None,
    *,
    y_shift_world: float = 0.0,
) -> bytes:
    """Build an exact 8,196-byte BW2 `"WB"` `sec1` terrain block from HGSS `.per` + `.bdhc` grids."""
    if len(per_grid) != CHUNK_TILES or any(len(row) != CHUNK_TILES for row in per_grid):
        raise ValueError(f"per_grid must be {CHUNK_TILES}x{CHUNK_TILES}")
    if height_grid is not None and (
        len(height_grid) != CHUNK_TILES
        or any(len(row) != CHUNK_TILES for row in height_grid)
    ):
        raise ValueError(f"height_grid must be {CHUNK_TILES}x{CHUNK_TILES}")

    out = bytearray(BW2_SEC1_SIZE)
    struct.pack_into("<HH", out, 0, CHUNK_TILES, CHUNK_TILES)
    for tz in range(CHUNK_TILES):
        for tx in range(CHUNK_TILES):
            beh, col = per_grid[tz][tx]
            tile_type = translate_hgss_tile(beh, col)
            if height_grid is None:
                y_world, nx, ny, nz = y_shift_world, 0.0, 1.0, 0.0
            else:
                cell = height_grid[tz][tx]
                if isinstance(cell, BdhcSample):
                    y_world = cell.y_world + y_shift_world
                    nx, ny, nz = cell.nx, cell.ny, cell.nz
                else:
                    y_world = float(cell) + y_shift_world
                    nx, ny, nz = 0.0, 1.0, 0.0
            slope_idx, offset_idx = quantize_bw2_height_plane(tx, tz, y_world, nx, ny, nz)
            shape_slope = (slope_idx << 2) & 0xFFFF  # shape = 0 (TILE_SHAPE_PLANE)
            struct.pack_into(
                "<HHI",
                out,
                4 + 8 * (tz * CHUNK_TILES + tx),
                shape_slope,
                offset_idx,
                tile_type & 0x7FFFFFFF,
            )
    return bytes(out)


def decode_bw2_sec1_tile(sec1: bytes, tx: int, tz: int) -> dict:
    """Sample a single tile `(tx, tz)` from a BW2 `sec1` terrain section."""
    if len(sec1) < BW2_SEC1_SIZE:
        raise ValueError(f"Invalid BW2 sec1 size: {len(sec1)} < {BW2_SEC1_SIZE}")
    width, height = struct.unpack_from("<HH", sec1, 0)
    if not (0 <= tx < width and 0 <= tz < height):
        raise ValueError(f"Tile ({tx}, {tz}) out of bounds ({width}x{height})")
    ss, oid, fl = struct.unpack_from("<HHI", sec1, 4 + 8 * (tz * width + tx))
    shape = ss & 3
    slope_idx = ss >> 2
    tile_type = fl & 0x7FFFFFFF
    diagonal = fl >> 31

    px = (tx - width / 2.0 + 0.5) * TILE_WORLD_SIZE
    pz = (tz - height / 2.0 + 0.5) * TILE_WORLD_SIZE
    if shape == 0 and slope_idx < len(_BW2_NORMALS_FLOAT) and oid < len(BW2_OFFSET_TABLE):
        nx, ny, nz = _BW2_NORMALS_FLOAT[slope_idx]
        d = BW2_OFFSET_TABLE[oid] / 4096.0
        y_world = -(d + nx * px + nz * pz) / ny if abs(ny) > 1e-6 else 0.0
    else:
        nx, ny, nz, y_world = 0.0, 1.0, 0.0, 0.0

    flags = (tile_type >> 16) & 0x7FFF
    tile_class = tile_type & 0xFFFF
    return {
        "x": tx,
        "z": tz,
        "shape": shape,
        "slope_idx": slope_idx,
        "offset_idx": oid,
        "diagonal": diagonal,
        "tile_type": tile_type,
        "tile_flags": flags,
        "tile_class": tile_class,
        "blocked": bool(flags & BW2_FLAG_COLLISION) or tile_class == 0xFF,
        "y_world": y_world,
        "normal": (nx, ny, nz),
    }


def apply_base_tile_overrides_to_sec1(
    sec1: bytes,
    base_sec1: bytes,
    coords: Sequence[tuple[int, int]],
) -> bytes:
    """Copy Base BB2's 31-bit `tile_type` onto audited `(local_x, local_z)` tiles.

    Preserves HGSS's quantized height plane (`shape_slope`, `offset_idx`, and
    diagonal bit) while keeping BW2's required collision semantics on warps,
    NPCs, and triggers (e.g. BW2 wall-warp `TILE_FLAG_COLLISION` for HGSS `0x6E`
    cave/door entrances and clearing retiled decorative obstacles on entity tiles).
    """
    if not coords:
        return sec1
    if len(sec1) < BW2_SEC1_SIZE or len(base_sec1) < BW2_SEC1_SIZE:
        raise ValueError("Both sec1 and base_sec1 must be at least BW2_SEC1_SIZE bytes")
    width, height = struct.unpack_from("<HH", sec1, 0)
    out = bytearray(sec1)
    for tx, tz in coords:
        if not (0 <= tx < width and 0 <= tz < height):
            raise ValueError(f"Tile override ({tx}, {tz}) out of bounds ({width}x{height})")
        off = 4 + 8 * (tz * width + tx)
        _, _, base_fl = struct.unpack_from("<HHI", base_sec1, off)
        ss, oid, cur_fl = struct.unpack_from("<HHI", out, off)
        merged_fl = (cur_fl & 0x80000000) | (base_fl & 0x7FFFFFFF)
        struct.pack_into("<HHI", out, off, ss, oid, merged_fl)
    return bytes(out)


# ---------------------------------------------------------------------------
# Nitro BMD0 / BTX0 inspection, TEX0 stripping, and BW2 "WB" packing
# ---------------------------------------------------------------------------


def _pad4(data: bytes) -> bytes:
    rem = len(data) % 4
    return data if rem == 0 else data + (b"\x00" * (4 - rem))


def strip_bmd0_tex0(nsbmd: bytes) -> bytes:
    """Return a valid `MDL0`-only `BMD0` matching Base BB2's `a/0/0/8` chunk models.

    Heartfelt-Gold `.nsbmd` files carry an embedded `TEX0` block exported by
    Pokemon DS Map Studio, whereas BW2 binds external area texture banks from
    `a/0/1/4` (`BTX0`) and keeps only `MDL0` inside `a/0/0/8`. All offsets inside
    `MDL0` are block-relative, so re-framing `MDL0` under a 1-block `BMD0` header
    is lossless and saves ~35-40 KB per chunk.
    """
    if len(nsbmd) < 20 or nsbmd[:4] != b"BMD0":
        raise ValueError("Expected a Nitro BMD0 (.nsbmd) binary")
    bom, version, _, hdr_size, nblocks = struct.unpack_from("<HHIHH", nsbmd, 4)
    if hdr_size != 16 or nblocks < 1 or 16 + 4 * nblocks > len(nsbmd):
        raise ValueError("Malformed BMD0 header")
    block_offsets = struct.unpack_from(f"<{nblocks}I", nsbmd, 16)
    mdl_block: bytes | None = None
    for off in block_offsets:
        if off + 8 <= len(nsbmd) and nsbmd[off : off + 4] == b"MDL0":
            blen = struct.unpack_from("<I", nsbmd, off + 4)[0]
            if off + blen > len(nsbmd):
                raise ValueError("Truncated MDL0 block in BMD0")
            mdl_block = _pad4(nsbmd[off : off + blen])
            break
    if mdl_block is None:
        raise ValueError("BMD0 contains no MDL0 block")
    new_size = 20 + len(mdl_block)
    header = struct.pack("<4sHHIHHI", b"BMD0", bom, version, new_size, 16, 1, 20)
    return header + mdl_block


def shift_bmd0_y(nsbmd: bytes, delta_y_world: float) -> bytes:
    """Shift every model's root node Y translation and bounding box in a Nitro `BMD0`.

    In Nitro G3D (`NNSi_G3dFuncSbc_NODEDESC`), root node translation is applied in
    `fx32` world units (`4096 == 1.0`) BEFORE `POSSCALE`, so shifting `node[0].trans.y`
    by `round(delta_y_world * 4096)` moves the entire 3D map mesh vertically to match
    BW2's world datum (e.g. `-16.0` for HGSS Overworld, `-32.0` for HGSS Caves) while
    preserving all vertex coordinates and display lists losslessly.

    Handles both root nodes with `NNS_G3D_SRTFLAG_TRANS_ZERO` set (clears bit 0,
    inserts 12-byte `VecFx32` translation, and relocates all subsequent offsets) and
    root nodes that already carry an explicit translation (updates `trans.y` in place).
    Also shifts `NNSG3dResMdlInfo.boxY` so `FieldChunk_CheckModelBBox` frustum culling
    remains exact.
    """
    if len(nsbmd) < 20 or nsbmd[:4] != b"BMD0":
        raise ValueError("Expected a Nitro BMD0 (.nsbmd) binary")
    if abs(delta_y_world) < 1e-9:
        return nsbmd

    bom, version, _, hdr_size, nblocks = struct.unpack_from("<HHIHH", nsbmd, 4)
    if hdr_size != 16 or nblocks < 1 or 16 + 4 * nblocks > len(nsbmd):
        raise ValueError("Malformed BMD0 header")
    block_offsets = list(struct.unpack_from(f"<{nblocks}I", nsbmd, 16))

    mdl_idx: int | None = None
    for bi, off in enumerate(block_offsets):
        if off + 8 <= len(nsbmd) and nsbmd[off : off + 4] == b"MDL0":
            mdl_idx = bi
            break
    if mdl_idx is None:
        raise ValueError("BMD0 contains no MDL0 block")

    # Slice all blocks in original order so optional TEX0 blocks are preserved cleanly.
    blocks: list[bytes] = []
    for off in block_offsets:
        if off + 8 > len(nsbmd):
            raise ValueError("Truncated block header in BMD0")
        blen = struct.unpack_from("<I", nsbmd, off + 4)[0]
        if blen < 8 or off + blen > len(nsbmd):
            raise ValueError("Truncated block payload in BMD0")
        blocks.append(nsbmd[off : off + blen])

    mdl = bytearray(blocks[mdl_idx])
    if len(mdl) < 24 or mdl[8] != 0:
        raise ValueError("Malformed MDL0 model dictionary")
    mdl_cnt = mdl[9]
    mdl_dh = 8 + 12 + 4 * mdl_cnt
    if mdl_dh + 4 + 4 * mdl_cnt > len(mdl):
        raise ValueError("Truncated MDL0 model dictionary")
    mdl_unit = struct.unpack_from("<H", mdl, mdl_dh)[0]
    if mdl_unit != 4:
        raise ValueError(f"Unexpected MDL0 model dict datum size {mdl_unit}")

    delta_y_fx32 = round(delta_y_world * 4096.0)
    # Process models from highest offset to lowest so inserting bytes in a later
    # model never invalidates offsets of earlier models still waiting to be processed.
    model_order = sorted(
        (
            (struct.unpack_from("<I", mdl, mdl_dh + 4 + 4 * i)[0], i)
            for i in range(mdl_cnt)
        ),
        reverse=True,
    )

    for m_rel, _ in model_order:
        if m_rel + 0x40 + 16 > len(mdl):
            raise ValueError("Truncated NNSG3dResMdl header in MDL0")

        # Update frustum-culling bounding box Y (boxY is fx16 scaled by boxPosScale).
        box_y = struct.unpack_from("<h", mdl, m_rel + 0x2E)[0]
        box_pos_scale = struct.unpack_from("<i", mdl, m_rel + 0x38)[0]
        if box_pos_scale > 0:
            delta_box_y = round(delta_y_world * 4096.0 * 4096.0 / box_pos_scale)
            new_box_y = max(-32768, min(32767, box_y + delta_box_y))
            struct.pack_into("<h", mdl, m_rel + 0x2E, new_box_y)

        # Parse NNSG3dResNodeInfo dictionary at m_rel + 0x40.
        nd_off = m_rel + 0x40
        if mdl[nd_off] != 0:
            raise ValueError("Malformed NNSG3dResNodeInfo dictionary")
        nd_cnt = mdl[nd_off + 1]
        if nd_cnt == 0:
            continue
        nd_dh = nd_off + 12 + 4 * nd_cnt
        if nd_dh + 4 + 4 * nd_cnt > len(mdl):
            raise ValueError("Truncated NNSG3dResNodeInfo dictionary")
        nd_unit = struct.unpack_from("<H", mdl, nd_dh)[0]
        if nd_unit != 4:
            raise ValueError(f"Unexpected nodeInfo dict datum size {nd_unit}")

        n0_rel = struct.unpack_from("<I", mdl, nd_dh + 4)[0]
        n0_abs = nd_off + n0_rel
        if n0_abs + 4 > len(mdl):
            raise ValueError("Truncated root NNSG3dResNodeData")
        flag = struct.unpack_from("<H", mdl, n0_abs)[0]

        if flag & 0x0001:
            # NNS_G3D_SRTFLAG_TRANS_ZERO was set: clear it and splice VecFx32(0, dy, 0).
            struct.pack_into("<H", mdl, n0_abs, flag & ~0x0001)
            insert_abs = n0_abs + 4
            insert_rel_nd = insert_abs - nd_off
            insert_rel_mdl = insert_abs - m_rel
            mdl[insert_abs:insert_abs] = struct.pack("<iii", 0, delta_y_fx32, 0)

            # Relocate any node data offsets in nodeInfo lying at/after insertion point.
            for ni in range(nd_cnt):
                pos = nd_dh + 4 + 4 * ni
                nr = struct.unpack_from("<I", mdl, pos)[0]
                if nr >= insert_rel_nd:
                    struct.pack_into("<I", mdl, pos, nr + 12)

            # Relocate model size + section offsets (ofsSbc, ofsMat, ofsShp, ofsEvpMtx).
            m_size = struct.unpack_from("<I", mdl, m_rel)[0]
            struct.pack_into("<I", mdl, m_rel, m_size + 12)
            for field_off in (4, 8, 12, 16):
                sec_rel = struct.unpack_from("<I", mdl, m_rel + field_off)[0]
                if sec_rel != 0 and sec_rel >= insert_rel_mdl:
                    struct.pack_into("<I", mdl, m_rel + field_off, sec_rel + 12)

            # Relocate any subsequent models in the MDL0 dictionary.
            for mi in range(mdl_cnt):
                pos = mdl_dh + 4 + 4 * mi
                other_rel = struct.unpack_from("<I", mdl, pos)[0]
                if other_rel > m_rel:
                    struct.pack_into("<I", mdl, pos, other_rel + 12)
        else:
            # Explicit VecFx32 translation already present at n0_abs + 4: update trans.y.
            if n0_abs + 16 > len(mdl):
                raise ValueError("Truncated root node translation vector")
            old_ty = struct.unpack_from("<i", mdl, n0_abs + 8)[0]
            struct.pack_into("<i", mdl, n0_abs + 8, old_ty + delta_y_fx32)

    mdl_padded = bytearray(_pad4(bytes(mdl)))
    struct.pack_into("<I", mdl_padded, 4, len(mdl_padded))
    blocks[mdl_idx] = bytes(mdl_padded)

    new_offsets: list[int] = []
    cur = 16 + 4 * nblocks
    padded_blocks: list[bytes] = []
    for blk in blocks:
        pb = _pad4(blk)
        new_offsets.append(cur)
        padded_blocks.append(pb)
        cur += len(pb)

    hdr = struct.pack(
        f"<4sHHIHH{nblocks}I", b"BMD0", bom, version, cur, 16, nblocks, *new_offsets
    )
    return hdr + b"".join(padded_blocks)


def pack_bw2_wb_chunk(
    nsbmd: bytes,
    sec1: bytes,
    props: bytes = b"\x00\x00\x00\x00",
    *,
    strip_embedded_tex: bool = True,
) -> bytes:
    """Pack `(nsbmd, sec1, props)` into an exact BW2 `"WB"` map chunk binary."""
    if len(nsbmd) < 20 or nsbmd[:4] != b"BMD0":
        raise ValueError("nsbmd must be a valid BMD0 binary")
    if len(sec1) < BW2_SEC1_SIZE:
        raise ValueError(f"sec1 must be at least {BW2_SEC1_SIZE} bytes, got {len(sec1)}")
    if len(props) < 4:
        raise ValueError("props section must contain at least a 4-byte u32 count")
    prop_count = struct.unpack_from("<I", props, 0)[0]
    if len(props) != 4 + 16 * prop_count:
        raise ValueError(
            f"props size {len(props)} does not match count {prop_count} (expected {4 + 16 * prop_count})"
        )

    model_blob = strip_bmd0_tex0(nsbmd) if strip_embedded_tex else _pad4(nsbmd)
    sec1_blob = _pad4(sec1)
    props_blob = _pad4(props)

    model_off = 20
    terrain_off = model_off + len(model_blob)
    props_off = terrain_off + len(sec1_blob)
    end_off = props_off + len(props_blob)

    header = struct.pack("<2sHIIII", b"WB", 3, model_off, terrain_off, props_off, end_off)
    return header + model_blob + sec1_blob + props_blob


def unpack_bw2_wb_chunk(chunk: bytes) -> tuple[bytes, bytes, bytes]:
    """Unpack and structurally validate a BW2 `"WB"` map chunk into `(nsbmd, sec1, props)`."""
    if len(chunk) < 20 or chunk[:2] != b"WB":
        raise ValueError("Expected a BW2 'WB' chunk")
    _, sec_count, o_mdl, o_ter, o_prp, o_end = struct.unpack_from("<2sHIIII", chunk, 0)
    if sec_count != 3:
        raise ValueError(f"Expected sectionCount=3 for WB chunk, got {sec_count}")
    if not (20 <= o_mdl < o_ter < o_prp <= o_end == len(chunk)):
        raise ValueError(
            f"Invalid WB offsets ({o_mdl}, {o_ter}, {o_prp}, {o_end}) for length {len(chunk)}"
        )
    nsbmd = chunk[o_mdl:o_ter]
    sec1 = chunk[o_ter:o_prp]
    props = chunk[o_prp:o_end]
    if nsbmd[:4] != b"BMD0":
        raise ValueError("WB section 0 is not a valid BMD0")
    if len(sec1) < BW2_SEC1_SIZE:
        raise ValueError(f"WB section 1 too short ({len(sec1)} bytes)")
    return nsbmd, sec1, props


def _read_nitro_dict_names(blob: bytes, dict_offset: int, expected_datum_size: int) -> list[str]:
    if dict_offset + 16 > len(blob) or blob[dict_offset] != 0:
        raise ValueError(f"Invalid Nitro dictionary header at 0x{dict_offset:x}")
    count = blob[dict_offset + 1]
    datum_hdr = dict_offset + 12 + 4 * count
    if datum_hdr + 4 > len(blob):
        raise ValueError("Truncated Nitro dictionary datum header")
    datum_size = struct.unpack_from("<H", blob, datum_hdr)[0]
    if datum_size != expected_datum_size:
        raise ValueError(
            f"Unexpected Nitro dictionary datum size {datum_size} (expected {expected_datum_size})"
        )
    names_off = datum_hdr + 4 + datum_size * count
    if names_off + 16 * count > len(blob):
        raise ValueError("Truncated Nitro dictionary name table")
    return [
        blob[names_off + 16 * i : names_off + 16 * (i + 1)]
        .split(b"\x00", 1)[0]
        .decode("ascii", errors="replace")
        for i in range(count)
    ]


def extract_bmd0_material_bindings(nsbmd: bytes) -> tuple[list[str], list[str]]:
    """Return `(texture_names, palette_names)` referenced by all models in a `BMD0`."""
    if len(nsbmd) < 20 or nsbmd[:4] != b"BMD0":
        raise ValueError("Expected a BMD0 binary")
    nblocks = struct.unpack_from("<H", nsbmd, 14)[0]
    block_offsets = struct.unpack_from(f"<{nblocks}I", nsbmd, 16)
    mdl_off = next(
        (o for o in block_offsets if o + 4 <= len(nsbmd) and nsbmd[o : o + 4] == b"MDL0"),
        None,
    )
    if mdl_off is None:
        raise ValueError("BMD0 missing MDL0 block")

    dict_off = mdl_off + 8
    mdl_count = nsbmd[dict_off + 1]
    datum_hdr = dict_off + 12 + 4 * mdl_count
    textures: list[str] = []
    palettes: list[str] = []
    for i in range(mdl_count):
        m_rel = struct.unpack_from("<I", nsbmd, datum_hdr + 4 + 4 * i)[0]
        m_off = mdl_off + m_rel
        mat_dict = m_off + struct.unpack_from("<I", nsbmd, m_off + 8)[0]
        tex_pair_rel, pal_pair_rel = struct.unpack_from("<HH", nsbmd, mat_dict)
        if tex_pair_rel:
            for name in _read_nitro_dict_names(nsbmd, mat_dict + tex_pair_rel, 4):
                if name not in textures:
                    textures.append(name)
        if pal_pair_rel:
            for name in _read_nitro_dict_names(nsbmd, mat_dict + pal_pair_rel, 4):
                if name not in palettes:
                    palettes.append(name)
    return textures, palettes


def extract_btx0_resources(nsbtx: bytes) -> tuple[list[str], list[str]]:
    """Return `(texture_names, palette_names)` provided by an `.nsbtx` (`BTX0`) or embedded `TEX0`."""
    if len(nsbtx) < 20:
        raise ValueError("Expected a BTX0/BMD0 texture container")
    magic = nsbtx[:4]
    if magic not in (b"BTX0", b"BMD0"):
        raise ValueError(f"Expected BTX0 or BMD0, got {magic!r}")
    nblocks = struct.unpack_from("<H", nsbtx, 14)[0]
    block_offsets = struct.unpack_from(f"<{nblocks}I", nsbtx, 16)
    tex_off = next(
        (o for o in block_offsets if o + 4 <= len(nsbtx) and nsbtx[o : o + 4] == b"TEX0"),
        None,
    )
    if tex_off is None:
        raise ValueError("Container has no TEX0 block")
    tex_dict_rel = struct.unpack_from("<H", nsbtx, tex_off + 14)[0]
    pal_dict_rel = struct.unpack_from("<I", nsbtx, tex_off + 52)[0]
    tex_names = _read_nitro_dict_names(nsbtx, tex_off + tex_dict_rel, 8)
    pal_names = _read_nitro_dict_names(nsbtx, tex_off + pal_dict_rel, 4)
    return tex_names, pal_names


def verify_nsbmd_textures(nsbmd: bytes, nsbtx: bytes) -> TextureVerificationResult:
    """Verify every texture and palette referenced by `nsbmd` exists in `nsbtx`."""
    req_tex, req_pal = extract_bmd0_material_bindings(nsbmd)
    avail_tex, avail_pal = extract_btx0_resources(nsbtx)
    avail_tex_set = set(avail_tex)
    avail_pal_set = set(avail_pal)
    missing_tex = [t for t in req_tex if t not in avail_tex_set]
    missing_pal = [p for p in req_pal if p not in avail_pal_set]
    return TextureVerificationResult(
        ok=(not missing_tex and not missing_pal),
        required_textures=req_tex,
        required_palettes=req_pal,
        missing_textures=missing_tex,
        missing_palettes=missing_pal,
        available_textures=avail_tex,
        available_palettes=avail_pal,
    )


# ---------------------------------------------------------------------------
# Nitro Patricia dictionaries, BTX0 merging, MDL0 material rebinding, & BW2 AB
# prop bundle construction (static town building shells + multi-area merging)
# ---------------------------------------------------------------------------

BW2_PROP_CAPACITY_PER_CHUNK = 32
BW2_PROP_BUNDLE_MAX_MODELS = 127
BW2_PROP_MAX_RESOURCE_ID = 511
# HGSS animation-only particle meshes (`wind` in New Bark, `hw_kemuri` chimney smoke in Azalea)
# that have no BCA animation when placed as static BW2 props.
SKIP_STATIC_BLD_MODEL_IDS: frozenset[int] = frozenset({28, 100})
# Full static building shells whose Base BB2 `sec2` prop at the same `(x, z)` is only
# a small animated sub-part (Mart signboard, Lighthouse beacon halo, or Cafe front door)
# because Base BB2 baked the building body into its terrain BMD0.
ALWAYS_INJECT_STATIC_BLD_MODEL_IDS: frozenset[int] = frozenset({1, 39, 63, 110, 118})

_TEX0_HEADER = struct.Struct("<4sIIHHHHIIHHHHIIIHHHHI")
_NITRO_TEX_BITS: dict[int, int] = {1: 8, 2: 2, 3: 4, 4: 8, 5: 2, 6: 8, 7: 16}
_NITRO_PAL_COLORS: dict[int, int] = {1: 32, 2: 4, 3: 16, 4: 256, 6: 8}


def _patricia_name_bit(key: bytes, bit_pos: int) -> int:
    byte_idx = bit_pos // 8
    return (key[byte_idx] >> (bit_pos % 8)) & 1 if byte_idx < len(key) else 0


def _patricia_diff_bit(first: bytes, second: bytes) -> int:
    for byte_idx in range(max(len(first), len(second)) - 1, -1, -1):
        left = first[byte_idx] if byte_idx < len(first) else 0
        right = second[byte_idx] if byte_idx < len(second) else 0
        if left != right:
            return byte_idx * 8 + (left ^ right).bit_length() - 1
    return 0


def _build_patricia_nodes(names: Sequence[str]) -> list[tuple[int, int, int, int]]:
    """Build Nitro G3D Patricia tree nodes `(refBit, idxLeft, idxRight, idxEntry)`."""
    if len(names) > 255:
        raise ValueError(f"Nitro dictionary supports at most 255 entries, got {len(names)}")
    if len(set(names)) != len(names):
        raise ValueError("Nitro dictionary names must be unique")
    keys = [n.encode("ascii") for n in names]
    if any(not k or len(k) > 16 for k in keys):
        raise ValueError("Nitro dictionary names must be 1..16 ASCII bytes")

    nodes: list[list[int]] = [[127, 0, 0, 0]]
    for entry_idx, key in enumerate(keys):
        parent, child = 0, nodes[0][1]
        while nodes[parent][0] > nodes[child][0]:
            parent = child
            child = nodes[child][2 if _patricia_name_bit(key, nodes[child][0]) else 1]
        leaf = keys[nodes[child][3]] if child else b""
        diff = _patricia_diff_bit(key, leaf)

        parent, child = 0, nodes[0][1]
        while nodes[parent][0] > nodes[child][0] and nodes[child][0] > diff:
            parent = child
            child = nodes[child][2 if _patricia_name_bit(key, nodes[child][0]) else 1]
        new_idx = len(nodes)
        if _patricia_name_bit(key, diff):
            node = [diff, child, new_idx, entry_idx]
        else:
            node = [diff, new_idx, child, entry_idx]
        nodes[parent][1 if nodes[parent][1] == child else 2] = new_idx
        nodes.append(node)

    order: list[int] = [0]

    def _visit(parent_idx: int) -> None:
        for child_idx in nodes[parent_idx][1:3]:
            if nodes[child_idx][0] < nodes[parent_idx][0] and child_idx not in order:
                order.append(child_idx)
                _visit(child_idx)

    _visit(0)
    if len(order) != len(nodes):
        raise ValueError("Disconnected Nitro Patricia search tree")
    remap = {old: new for new, old in enumerate(order)}
    return [
        (nodes[old][0], remap[nodes[old][1]], remap[nodes[old][2]], nodes[old][3])
        for old in order
    ]


def build_nitro_dict(names: Sequence[str], records: Sequence[bytes]) -> bytes:
    """Serialize a valid Nitro G3D dictionary with Patricia search tree."""
    if len(names) != len(records):
        raise ValueError("names and records length mismatch")
    datum_size = len(records[0]) if records else 4
    if any(len(r) != datum_size for r in records):
        raise ValueError("All Nitro dictionary records must share the same byte length")
    count = len(names)
    nodes = _build_patricia_nodes(names)
    total_size = 16 + (20 + datum_size) * count
    out = bytearray(struct.pack("<BBHHH", 0, count, total_size, 8, 12 + 4 * count))
    for node in nodes:
        out.extend(bytes(node))
    out.extend(struct.pack("<HH", datum_size, 4 + datum_size * count))
    for rec in records:
        out.extend(rec)
    for name in names:
        out.extend(name.encode("ascii").ljust(16, b"\x00"))
    return bytes(out)


def lookup_nitro_dict(blob: bytes, dict_offset: int, name: str) -> int | None:
    """Perform an exact Nitro SDK Patricia search in a dictionary, returning entry index or None."""
    if dict_offset + 16 > len(blob) or blob[dict_offset] != 0:
        raise ValueError(f"Invalid Nitro dictionary at 0x{dict_offset:x}")
    count = blob[dict_offset + 1]
    if count == 0:
        return None
    key = name.encode("ascii")[:16].ljust(16, b"\x00")
    nodes_off = dict_offset + 8
    cur = 0
    nxt = blob[nodes_off + 1]
    while blob[nodes_off + 4 * cur] > blob[nodes_off + 4 * nxt]:
        cur = nxt
        ref_bit = blob[nodes_off + 4 * cur]
        bit = (key[ref_bit >> 3] >> (ref_bit & 7)) & 1
        nxt = blob[nodes_off + 4 * cur + (2 if bit else 1)]
    entry_idx = blob[nodes_off + 4 * nxt + 3]
    datum_hdr = dict_offset + 12 + 4 * count
    datum_size = struct.unpack_from("<H", blob, datum_hdr)[0]
    names_off = datum_hdr + 4 + datum_size * count
    cand = blob[names_off + 16 * entry_idx : names_off + 16 * (entry_idx + 1)]
    return entry_idx if cand == key else None


def replace_nitro_dict_names(
    buf: bytearray,
    dict_offset: int,
    new_names: Sequence[str],
) -> None:
    """Rewrite entry names and rebuild the Patricia search tree of a Nitro dict in place."""
    if dict_offset + 16 > len(buf) or buf[dict_offset] != 0:
        raise ValueError(f"Invalid Nitro dictionary at 0x{dict_offset:x}")
    count = buf[dict_offset + 1]
    if len(new_names) != count:
        raise ValueError(f"Expected {count} names for Nitro dict, got {len(new_names)}")
    nodes = _build_patricia_nodes(new_names)
    for idx, node in enumerate(nodes):
        buf[dict_offset + 8 + 4 * idx : dict_offset + 12 + 4 * idx] = bytes(node)
    datum_hdr = dict_offset + 12 + 4 * count
    datum_size = struct.unpack_from("<H", buf, datum_hdr)[0]
    names_off = datum_hdr + 4 + datum_size * count
    for idx, name in enumerate(new_names):
        buf[names_off + 16 * idx : names_off + 16 * (idx + 1)] = (
            name.encode("ascii").ljust(16, b"\x00")
        )


def extract_bmd0_material_pairs(nsbmd: bytes) -> list[tuple[str, str | None]]:
    """Return unique `(tex_name, pal_name)` pairs bound to each material across all models in `nsbmd`."""
    if len(nsbmd) < 20 or nsbmd[:4] != b"BMD0":
        raise ValueError("Expected a BMD0 binary")
    nblocks = struct.unpack_from("<H", nsbmd, 14)[0]
    block_offsets = struct.unpack_from(f"<{nblocks}I", nsbmd, 16)
    mdl_off = next(
        (o for o in block_offsets if o + 4 <= len(nsbmd) and nsbmd[o : o + 4] == b"MDL0"),
        None,
    )
    if mdl_off is None:
        raise ValueError("BMD0 missing MDL0 block")

    dict_off = mdl_off + 8
    mdl_count = nsbmd[dict_off + 1]
    datum_hdr = dict_off + 12 + 4 * mdl_count
    pairs: list[tuple[str, str | None]] = []
    seen: set[tuple[str, str | None]] = set()

    for i in range(mdl_count):
        m_rel = struct.unpack_from("<I", nsbmd, datum_hdr + 4 + 4 * i)[0]
        m_off = mdl_off + m_rel
        mat_off = m_off + struct.unpack_from("<I", nsbmd, m_off + 8)[0]
        tex_pair_rel, pal_pair_rel = struct.unpack_from("<HH", nsbmd, mat_off)

        def _read_mat_map(rel: int) -> dict[int, str]:
            if not rel:
                return {}
            doff = mat_off + rel
            cnt = nsbmd[doff + 1]
            dh = doff + 12 + 4 * cnt
            names_at = dh + 4 + 4 * cnt
            out_map: dict[int, str] = {}
            for idx in range(cnt):
                rel_list, n_mat, _ = struct.unpack_from("<HBB", nsbmd, dh + 4 + 4 * idx)
                nm = (
                    nsbmd[names_at + 16 * idx : names_at + 16 * (idx + 1)]
                    .split(b"\x00", 1)[0]
                    .decode("ascii", errors="replace")
                )
                for mi in nsbmd[mat_off + rel_list : mat_off + rel_list + n_mat]:
                    out_map[mi] = nm
            return out_map

        mat_to_tex = _read_mat_map(tex_pair_rel)
        mat_to_pal = _read_mat_map(pal_pair_rel)
        for mi, tname in sorted(mat_to_tex.items()):
            pair = (tname, mat_to_pal.get(mi))
            if pair not in seen:
                seen.add(pair)
                pairs.append(pair)
    return pairs


def rename_bmd0_material_bindings(
    nsbmd: bytes,
    tex_renames: dict[str, str],
    pal_renames: dict[str, str],
) -> bytes:
    """Rename texture and/or palette bindings inside every `MDL0` material dict in place."""
    if not tex_renames and not pal_renames:
        return nsbmd
    if len(nsbmd) < 20 or nsbmd[:4] != b"BMD0":
        raise ValueError("Expected a BMD0 binary")
    out = bytearray(nsbmd)
    nblocks = struct.unpack_from("<H", out, 14)[0]
    block_offsets = struct.unpack_from(f"<{nblocks}I", out, 16)
    mdl_off = next(
        (o for o in block_offsets if o + 4 <= len(out) and out[o : o + 4] == b"MDL0"),
        None,
    )
    if mdl_off is None:
        raise ValueError("BMD0 missing MDL0 block")

    dict_off = mdl_off + 8
    mdl_count = out[dict_off + 1]
    datum_hdr = dict_off + 12 + 4 * mdl_count
    for i in range(mdl_count):
        m_rel = struct.unpack_from("<I", out, datum_hdr + 4 + 4 * i)[0]
        m_off = mdl_off + m_rel
        mat_off = m_off + struct.unpack_from("<I", out, m_off + 8)[0]
        tex_pair_rel, pal_pair_rel = struct.unpack_from("<HH", out, mat_off)
        if tex_pair_rel and tex_renames:
            old_names = _read_nitro_dict_names(bytes(out), mat_off + tex_pair_rel, 4)
            updated = [tex_renames.get(n, n) for n in old_names]
            if updated != old_names:
                replace_nitro_dict_names(out, mat_off + tex_pair_rel, updated)
        if pal_pair_rel and pal_renames:
            old_names = _read_nitro_dict_names(bytes(out), mat_off + pal_pair_rel, 4)
            updated = [pal_renames.get(n, n) for n in old_names]
            if updated != old_names:
                replace_nitro_dict_names(out, mat_off + pal_pair_rel, updated)
    return bytes(out)


@dataclass
class NitroTexSet:
    """Parsed Nitro G3D `TEX0` texture + palette bank (non-4x4 formats)."""

    textures: list[list] = field(default_factory=list)  # [name, params, extra]
    palettes: list[list] = field(default_factory=list)  # [name, byte_offset, flag]
    texels: bytes = b""
    palette_data: bytes = b""
    keys: tuple[int, int, int, int] = (0, 0, 0, _TEX0_HEADER.size)
    flags: tuple[int, int, int] = (0, 0, 0)


def read_nitro_tex_set(blob: bytes) -> NitroTexSet:
    """Parse a Nitro `BTX0` (or `BMD0` with an embedded `TEX0` block) into a `NitroTexSet`."""
    if len(blob) < 20 or blob[:4] not in (b"BTX0", b"BMD0"):
        raise ValueError("Expected a Nitro BTX0 or BMD0 binary")
    nblocks = struct.unpack_from("<H", blob, 14)[0]
    offs = struct.unpack_from(f"<{nblocks}I", blob, 16)
    base = next(
        (o for o in offs if o + _TEX0_HEADER.size <= len(blob) and blob[o : o + 4] == b"TEX0"),
        None,
    )
    if base is None:
        raise ValueError("Container has no TEX0 block")
    (
        magic,
        _size,
        key,
        tex_size,
        tex_dict,
        flag,
        _,
        tex_at,
        key4,
        size4,
        dict4,
        flag4,
        _,
        _at4,
        _index4,
        keyp,
        pal_size,
        flagp,
        pal_dict,
        _,
        pal_at,
    ) = _TEX0_HEADER.unpack_from(blob, base)
    if magic != b"TEX0" or size4 != 0:
        raise ValueError(f"Unsupported TEX0 block (magic={magic!r}, size4={size4})")

    def _read_entries(doff: int, dsz: int) -> tuple[list[str], list[bytes]]:
        cnt = blob[doff + 1]
        dh = doff + 12 + 4 * cnt
        if struct.unpack_from("<H", blob, dh)[0] != dsz:
            raise ValueError("Unexpected Nitro dictionary datum size in TEX0")
        recs = [blob[dh + 4 + dsz * i : dh + 4 + dsz * (i + 1)] for i in range(cnt)]
        names_at = dh + 4 + dsz * cnt
        names = [
            blob[names_at + 16 * i : names_at + 16 * (i + 1)]
            .split(b"\x00", 1)[0]
            .decode("ascii", errors="replace")
            for i in range(cnt)
        ]
        return names, recs

    t_names, t_recs = _read_entries(base + tex_dict, 8)
    p_names, p_recs = _read_entries(base + pal_dict, 4)

    return NitroTexSet(
        textures=[[n, *struct.unpack("<II", r)] for n, r in zip(t_names, t_recs)],
        palettes=[
            [n, struct.unpack("<H", r[:2])[0] << 3, struct.unpack("<H", r[2:])[0]]
            for n, r in zip(p_names, p_recs)
        ],
        texels=bytes(blob[base + tex_at : base + tex_at + (tex_size << 3)]),
        palette_data=bytes(blob[base + pal_at : base + pal_at + (pal_size << 3)]),
        keys=(key, key4, keyp, dict4),
        flags=(flag, flag4, flagp),
    )


def write_nitro_tex_set(ts: NitroTexSet) -> bytes:
    """Serialize a `NitroTexSet` back into a valid Nitro `BTX0` binary."""
    tex_dict_blob = build_nitro_dict(
        [t[0] for t in ts.textures],
        [struct.pack("<II", t[1], t[2]) for t in ts.textures],
    )
    pal_dict_blob = build_nitro_dict(
        [p[0] for p in ts.palettes],
        [struct.pack("<HH", p[1] >> 3, p[2]) for p in ts.palettes],
    )
    texels = ts.texels + (b"\x00" * (-len(ts.texels) % 8))
    pal_data = ts.palette_data + (b"\x00" * (-len(ts.palette_data) % 8))
    if (len(texels) >> 3) > 0xFFFF:
        raise ValueError(f"Merged TEX0 texels exceed 512 KB limit ({len(texels)} bytes)")
    if (len(pal_data) >> 3) > 0xFFFF:
        raise ValueError(f"Merged TEX0 palettes exceed 512 KB limit ({len(pal_data)} bytes)")

    tex_dict_off = _TEX0_HEADER.size
    pal_dict_off = tex_dict_off + len(tex_dict_blob)
    tex_at = pal_dict_off + len(pal_dict_blob)
    pal_at = tex_at + len(texels)
    block_size = pal_at + len(pal_data)

    key, key4, keyp, dict4 = ts.keys
    flag, flag4, flagp = ts.flags
    hdr = _TEX0_HEADER.pack(
        b"TEX0",
        block_size,
        key,
        len(texels) >> 3,
        tex_dict_off,
        flag,
        0,
        tex_at,
        key4,
        0,
        dict4,
        flag4,
        0,
        pal_at,
        pal_at,
        keyp,
        len(pal_data) >> 3,
        flagp,
        pal_dict_off,
        0,
        pal_at,
    )
    tex0 = hdr + tex_dict_blob + pal_dict_blob + texels + pal_data
    return b"BTX0" + struct.pack("<HHIHHI", 0xFEFF, 1, 20 + len(tex0), 16, 1, 20) + tex0


def _nitro_tex_slice(params: int) -> tuple[int, int]:
    width = 8 << ((params >> 20) & 7)
    height = 8 << ((params >> 23) & 7)
    kind = (params >> 26) & 7
    if kind == 5 or kind not in _NITRO_TEX_BITS:
        raise ValueError(f"Unsupported Nitro texture format kind={kind}")
    return (params & 0xFFFF) << 3, width * height * _NITRO_TEX_BITS[kind] // 8


def _alloc_unique_nitro_name(existing: set[str], prefix: str, counter: list[int]) -> str:
    clean_prefix = "".join(ch for ch in prefix if 32 < ord(ch) < 127)[:10] or "hg"
    while True:
        cand = f"{clean_prefix}_{counter[0]}"[:16]
        counter[0] += 1
        if cand not in existing:
            return cand


def _infer_source_palette_sizes(source: NitroTexSet) -> dict[str, int]:
    """Estimate exact byte length of each palette in `source` from sorted offsets."""
    offsets = sorted({p[1] for p in source.palettes})
    out: dict[str, int] = {}
    for name, off, _ in source.palettes:
        idx = bisect.bisect_right(offsets, off)
        nxt = offsets[idx] if idx < len(offsets) else len(source.palette_data)
        span = max(8, min(512, nxt - off))
        out[name] = min(span, len(source.palette_data) - off)
    return out


def merge_nitro_tex_set(
    target: NitroTexSet,
    source: NitroTexSet,
    *,
    req_textures: Sequence[str] | None = None,
    req_palettes: Sequence[str] | None = None,
    pal_byte_sizes: dict[str, int] | None = None,
    rename_prefix: str = "hg",
    allow_rename: bool = True,
) -> tuple[dict[str, str], dict[str, str]]:
    """Merge textures & palettes from `source` into `target` in place.

    Identical textures/palettes are deduplicated; name collisions with differing
    image or color bytes are automatically renamed (up to 16 ASCII bytes) when
    `allow_rename=True`, returning `(tex_renames, pal_renames)` for `MDL0` rebinding.
    """
    src_tex = {t[0]: (t[1], t[2]) for t in source.textures}
    src_pal = {p[0]: (p[1], p[2]) for p in source.palettes}
    tgt_tex = {t[0]: (t[1], t[2]) for t in target.textures}
    tgt_pal = {p[0]: (p[1], p[2]) for p in target.palettes}

    tex_names_to_add = list(req_textures) if req_textures is not None else [t[0] for t in source.textures]
    pal_names_to_add = list(req_palettes) if req_palettes is not None else [p[0] for p in source.palettes]

    inferred_pal_sizes = _infer_source_palette_sizes(source)
    tex_renames: dict[str, str] = {}
    pal_renames: dict[str, str] = {}
    existing_tex_names = set(tgt_tex.keys())
    existing_pal_names = set(tgt_pal.keys())
    rename_counter = [0]

    for name in tex_names_to_add:
        if name not in src_tex:
            raise ValueError(f"Source TEX0 missing required texture {name!r}")
        params, extra = src_tex[name]
        s_off, s_len = _nitro_tex_slice(params)
        img = source.texels[s_off : s_off + s_len]
        norm_params = params & ~0xFFFF

        dest_name = name
        if name in tgt_tex:
            t_params, t_extra = tgt_tex[name]
            t_off, t_len = _nitro_tex_slice(t_params)
            t_img = target.texels[t_off : t_off + t_len]
            if (t_params & ~0xFFFF) == norm_params and t_extra == extra and t_img == img:
                continue
            if not allow_rename:
                continue
            dest_name = _alloc_unique_nitro_name(existing_tex_names, rename_prefix, rename_counter)
            tex_renames[name] = dest_name

        if len(target.textures) >= 255:
            raise ValueError("Merged TEX0 exceeded 255-texture Nitro dictionary limit")
        padded = target.texels + (b"\x00" * (-len(target.texels) % 8))
        if len(padded) + len(img) > (0xFFFF << 3):
            raise ValueError("Merged TEX0 exceeded 512 KB texel address space")
        new_params = norm_params | (len(padded) >> 3)
        target.texels = padded + img
        target.textures.append([dest_name, new_params, extra])
        tgt_tex[dest_name] = (new_params, extra)
        existing_tex_names.add(dest_name)

    for name in pal_names_to_add:
        if name not in src_pal:
            raise ValueError(f"Source TEX0 missing required palette {name!r}")
        s_off, s_flag = src_pal[name]
        p_len = (
            pal_byte_sizes[name]
            if pal_byte_sizes is not None and name in pal_byte_sizes
            else inferred_pal_sizes.get(name, 32)
        )
        p_len = min(p_len, len(source.palette_data) - s_off)
        colors = source.palette_data[s_off : s_off + p_len]

        dest_name = name
        if name in tgt_pal:
            t_off, t_flag = tgt_pal[name]
            t_colors = target.palette_data[t_off : t_off + len(colors)]
            if t_colors == colors and t_flag == s_flag:
                continue
            if not allow_rename:
                continue
            dest_name = _alloc_unique_nitro_name(existing_pal_names, f"{rename_prefix}p", rename_counter)
            pal_renames[name] = dest_name

        if len(target.palettes) >= 255:
            raise ValueError("Merged TEX0 exceeded 255-palette Nitro dictionary limit")
        # TEX0 offsets count 8-byte units, but GX PLTT_BASE discards the low
        # bit for every format except four-color palettes.
        alignment = 8 if s_flag & 1 else 16
        padded = target.palette_data + (b"\x00" * (-len(target.palette_data) % alignment))
        if len(padded) + len(colors) > (0xFFFF << 3):
            raise ValueError("Merged TEX0 exceeded 512 KB palette address space")
        new_off = len(padded)
        target.palette_data = padded + colors
        target.palettes.append([dest_name, new_off, s_flag])
        tgt_pal[dest_name] = (new_off, s_flag)
        existing_pal_names.add(dest_name)

    return tex_renames, pal_renames


def compute_bmd0_palette_sizes(nsbmd: bytes, tex_set: NitroTexSet) -> dict[str, int]:
    """Compute exact byte lengths for each palette referenced by `nsbmd` using its bound texture formats."""
    tex_kind = {t[0]: (t[1] >> 26) & 7 for t in tex_set.textures}
    pal_sizes: dict[str, int] = {}
    for tname, pname in extract_bmd0_material_pairs(nsbmd):
        if pname is None:
            continue
        kind = tex_kind.get(tname)
        if kind is not None and kind in _NITRO_PAL_COLORS:
            need = 2 * _NITRO_PAL_COLORS[kind]
            if need > pal_sizes.get(pname, 0):
                pal_sizes[pname] = need
    return pal_sizes


def parse_bw2_prop_bundle(bundle_blob: bytes) -> dict:
    """Parse a BW2 `a/2/2/5` or `a/2/2/6` `AB` field prop bundle."""
    if len(bundle_blob) < 4 or bundle_blob[:2] != b"AB" or (bundle_blob[2] & 1):
        raise ValueError("Invalid BW2 AB prop bundle header")
    count = bundle_blob[2] >> 1
    if count > BW2_PROP_BUNDLE_MAX_MODELS:
        raise ValueError(f"Prop bundle exceeds max models ({count} > {BW2_PROP_BUNDLE_MAX_MODELS})")
    if 4 + 8 * count > len(bundle_blob):
        raise ValueError("Truncated BW2 AB prop bundle offset table")
    offsets = list(struct.unpack_from(f"<{2 * count}I", bundle_blob, 4))
    info_blobs: list[bytes] = []
    model_blobs: list[bytes] = []
    resource_ids: list[int] = []
    for i in range(count):
        i_start = offsets[i]
        i_end = offsets[i + 1] if i + 1 < count else offsets[count]
        m_start = offsets[count + i]
        m_end = offsets[count + i + 1] if i + 1 < count else len(bundle_blob)
        info_blobs.append(bundle_blob[i_start:i_end])
        model_blobs.append(bundle_blob[m_start:m_end])
        resource_ids.append(struct.unpack_from("<H", bundle_blob, i_start)[0])
    return {
        "count": count,
        "reserved_byte": bundle_blob[3],
        "resource_ids": resource_ids,
        "info_blobs": info_blobs,
        "model_blobs": model_blobs,
    }


def build_static_prop_resource_info(resource_id: int) -> bytes:
    """Build a 36-byte BW2 static `FieldPropResourceInfo` (no door, no animations)."""
    if not (0 <= resource_id <= BW2_PROP_MAX_RESOURCE_ID):
        raise ValueError(f"BW2 prop resource_id {resource_id} out of range 0..{BW2_PROP_MAX_RESOURCE_ID}")
    return struct.pack(
        "<HHHhhhHHBBBB4I",
        resource_id,
        0,  # type = 0 (static)
        0xFFFF,  # doorResourceId = FIELD_PROP_DOOR_NONE
        0,
        0,
        0,  # doorX, doorY, doorZ
        0,
        0,  # unk0c, unk0e
        0,  # controllerType = FIELD_PROP_ANMCNT_STATIC
        0,  # unk1
        0,  # ambientAnimationCount
        0,  # unk3
        0xFFFFFFFF,
        0xFFFFFFFF,
        0xFFFFFFFF,
        0xFFFFFFFF,
    )


def allocate_prop_resource_ids(used_ids: set[int], count: int) -> list[int]:
    """Allocate `count` unused BW2 prop `resourceId` values in `0..511` (scanning downward)."""
    allocated: list[int] = []
    for cand in range(BW2_PROP_MAX_RESOURCE_ID, -1, -1):
        if cand not in used_ids:
            allocated.append(cand)
            used_ids.add(cand)
            if len(allocated) == count:
                return allocated
    raise ValueError(f"Insufficient free BW2 prop resource IDs for {count} models")


def append_models_to_prop_bundle(
    bundle_blob: bytes,
    models: Sequence[tuple[int, bytes]],
) -> bytes:
    """Append `(resource_id, mdl0_only_bmd0)` static models to a BW2 `AB` prop bundle."""
    parsed = parse_bw2_prop_bundle(bundle_blob)
    used_ids = set(parsed["resource_ids"])
    info_blobs = list(parsed["info_blobs"])
    model_blobs = list(parsed["model_blobs"])

    for res_id, bmd in models:
        if res_id in used_ids:
            raise ValueError(f"Duplicate BW2 prop resource_id {res_id} in bundle")
        if len(bmd) < 20 or bmd[:4] != b"BMD0":
            raise ValueError(f"Appended prop model (res_id={res_id}) must be a BMD0 binary")
        used_ids.add(res_id)
        info_blobs.append(build_static_prop_resource_info(res_id))
        model_blobs.append(_pad4(strip_bmd0_tex0(bmd)))

    return pack_bw2_prop_bundle(info_blobs, model_blobs, parsed["reserved_byte"])


def pack_bw2_prop_bundle(info_blobs: Sequence[bytes], model_blobs: Sequence[bytes], reserved: int) -> bytes:
    """Assemble the parallel resource info and model sections of a field bundle."""
    if len(info_blobs) != len(model_blobs):
        raise ValueError("Mismatched field prop model and info counts")
    new_count = len(info_blobs)
    if new_count > BW2_PROP_BUNDLE_MAX_MODELS:
        raise ValueError(
            f"Appended prop bundle exceeds BW2 max ({new_count} > {BW2_PROP_BUNDLE_MAX_MODELS})"
        )

    header_len = 4 + 8 * new_count + 4  # trailing end-of-file offset sentinel (AB archive format)
    offsets: list[int] = []
    body = bytearray()
    for info in info_blobs:
        offsets.append(header_len + len(body))
        body.extend(_pad4(info))
    for mdl in model_blobs:
        offsets.append(header_len + len(body))
        body.extend(_pad4(mdl))
    total_size = header_len + len(body)
    offsets.append(total_size)

    hdr = struct.pack(
        f"<2sBB{2 * new_count + 1}I",
        b"AB",
        (new_count << 1) & 0xFF,
        reserved,
        *offsets,
    )
    return hdr + bytes(body)


def unpack_bw2_props(props_blob: bytes) -> list[dict]:
    """Unpack a BW2 `sec2` props block into a list of `FieldPropSourceInfo` dicts."""
    if len(props_blob) < 4:
        raise ValueError("Invalid BW2 props block (< 4 bytes)")
    count = struct.unpack_from("<I", props_blob, 0)[0]
    if len(props_blob) != 4 + 16 * count:
        raise ValueError(
            f"BW2 props size mismatch: len={len(props_blob)}, count={count}"
        )
    out: list[dict] = []
    for i in range(count):
        x, y, z, rot_y, hi, lo = struct.unpack_from("<iiiHBB", props_blob, 4 + 16 * i)
        out.append(
            {
                "x": x,
                "y": y,
                "z": z,
                "rotation_y": rot_y,
                "resource_id": lo + (hi << 8),
            }
        )
    return out


def pack_bw2_props(entries: Sequence[dict]) -> bytes:
    """Pack a list of `FieldPropSourceInfo` dicts into a BW2 `sec2` props block."""
    if len(entries) > BW2_PROP_CAPACITY_PER_CHUNK:
        raise ValueError(
            f"Chunk exceeds BW2 propCapacity1 ({len(entries)} > {BW2_PROP_CAPACITY_PER_CHUNK})"
        )
    buf = bytearray(4 + 16 * len(entries))
    struct.pack_into("<I", buf, 0, len(entries))
    for i, item in enumerate(entries):
        rid = int(item["resource_id"])
        if not (0 <= rid <= BW2_PROP_MAX_RESOURCE_ID):
            raise ValueError(f"Prop resource_id {rid} out of range 0..{BW2_PROP_MAX_RESOURCE_ID}")
        struct.pack_into(
            "<iiiHBB",
            buf,
            4 + 16 * i,
            int(item["x"]),
            int(item["y"]),
            int(item["z"]),
            int(item.get("rotation_y", 0)) & 0xFFFF,
            (rid >> 8) & 0xFF,
            rid & 0xFF,
        )
    return bytes(buf)


def hgss_bld_to_bw2_prop(
    rec: BldRecord,
    resource_id: int,
    *,
    y_shift_world: float = 0.0,
) -> dict:
    """Convert one HGSS `.bld` record to a BW2 `FieldPropSourceInfo` dict.

    BW2's `FieldPropSystem_InstantiateFromInfo` sets `pos = (info.x, info.y, -info.z)`
    in fx32 units (1 tile = 16.0 world units = 65536 fx32), so we negate `rec.z`
    and apply `y_shift_world * 4096` to `rec.y * 65536`.
    """
    return {
        "x": round(rec.x * 65536.0),
        "y": round(rec.y * 65536.0 + y_shift_world * 4096.0),
        "z": round(-rec.z * 65536.0),
        "rotation_y": rec.ry & 0xFFFF,
        "resource_id": resource_id,
    }


def filter_new_hgss_blds(
    bld_records: Sequence[BldRecord],
    chunk_cx: int,
    chunk_cy: int,
    bb2_global_xz: Sequence[tuple[float, float]],
    *,
    tol: float = 0.35,
    skip_model_ids: frozenset[int] = SKIP_STATIC_BLD_MODEL_IDS,
    always_inject_model_ids: frozenset[int] = ALWAYS_INJECT_STATIC_BLD_MODEL_IDS,
) -> list[BldRecord]:
    """Filter HGSS `.bld` records to static buildings not already covered by Base BB2 `sec2` props.

    Deduplication is performed in matrix-global `(cx * 32 + x, cy * 32 + z)` tile
    coordinates so doors and buildings straddling chunk borders (e.g. Olivine City,
    Violet City) match their Base BB2 animated counterparts in adjacent chunks.
    """
    out: list[BldRecord] = []
    for rec in bld_records:
        if rec.model_id in skip_model_ids:
            continue
        if rec.model_id in always_inject_model_ids:
            out.append(rec)
            continue
        gx = chunk_cx * CHUNK_TILES + rec.x
        gz = chunk_cy * CHUNK_TILES + rec.z
        if any(abs(gx - bx) <= tol and abs(gz - bz) <= tol for bx, bz in bb2_global_xz):
            continue
        out.append(rec)
    return out


# ---------------------------------------------------------------------------
# BW2 ZoneEntities (a/1/2/6) parsing & walkability/warp drift auditing
# ---------------------------------------------------------------------------


def parse_bw2_entities(entities_blob: bytes) -> dict:
    """Parse a BW2 `a/1/2/6` ZoneEntities file into BG events, NPCs, Warps, and Triggers."""
    if len(entities_blob) < 8:
        return {"bg_events": [], "npcs": [], "warps": [], "triggers": []}

    bg_cnt, npc_cnt, warp_cnt, trig_cnt = entities_blob[4:8]
    off = 8
    bg_events = []
    for i in range(bg_cnt):
        if off + 20 > len(entities_blob):
            break
        scr, cond, direction, is_rail, gx, gz, gy = struct.unpack_from(
            "<4Hiii", entities_blob, off
        )
        off += 20
        bg_events.append(
            {
                "index": i,
                "script_id": scr,
                "condition": cond,
                "direction": direction,
                "is_rail": bool(is_rail),
                "x": gx,
                "z": gz,
                "y": gy,
            }
        )

    npcs = []
    for i in range(npc_cnt):
        if off + 36 > len(entities_blob):
            break
        vals = struct.unpack_from("<12HIHHi", entities_blob, off)
        off += 36
        npcs.append(
            {
                "index": i,
                "uid": vals[0],
                "model_id": vals[1],
                "move_code": vals[2],
                "script_id": vals[5],
                "is_rail": bool(vals[12]),
                "x": vals[13],
                "z": vals[14],
                "y": vals[15],
            }
        )

    warps = []
    for i in range(warp_cnt):
        if off + 20 > len(entities_blob):
            break
        dz, dw, direction, trans, is_rail, wx, wy, wz, w, h, unk = struct.unpack_from(
            "<HHBBHhhhHHH", entities_blob, off
        )
        off += 20
        warps.append(
            {
                "index": i,
                "dest_zone": dz,
                "dest_warp": dw,
                "direction": direction,
                "transition_type": trans,
                "is_rail": bool(is_rail),
                "world_x": wx,
                "world_y": wy,
                "world_z": wz,
                "x": wx // 16,
                "z": wz // 16,
                "width": max(1, w),
                "height": max(1, h),
            }
        )

    triggers = []
    for i in range(trig_cnt):
        if off + 22 > len(entities_blob):
            break
        scr, wval, wid, typ, is_rail, gx, gz, w, h, gy, unk = struct.unpack_from(
            "<5H4HhH", entities_blob, off
        )
        off += 22
        triggers.append(
            {
                "index": i,
                "script_id": scr,
                "work_value": wval,
                "work_id": wid,
                "type": typ,
                "is_rail": bool(is_rail),
                "x": gx,
                "z": gz,
                "width": max(1, w),
                "height": max(1, h),
                "y": gy,
            }
        )

    return {
        "bg_events": bg_events,
        "npcs": npcs,
        "warps": warps,
        "triggers": triggers,
    }


def align_wall_warp_heights(
    sec1: bytes, entities_blob: bytes, origin_x: int, origin_z: int
) -> bytes:
    """Match a push-in warp to its landing when the wall samples a different plane."""
    out = bytearray(sec1)
    for warp in parse_bw2_entities(entities_blob)["warps"]:
        if warp["is_rail"] or warp["width"] != 1 or warp["height"] != 1:
            continue
        x, z = warp["x"] - origin_x, warp["z"] - origin_z
        # A chunk edge cannot establish a unique approach without its neighbor.
        if not (0 < x < CHUNK_TILES - 1 and 0 < z < CHUNK_TILES - 1):
            continue
        tile = decode_bw2_sec1_tile(sec1, x, z)
        y = warp["world_y"]
        if not tile["blocked"] or round(tile["y_world"]) == y:
            continue
        approaches = []
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            neighbor = decode_bw2_sec1_tile(sec1, x + dx, z + dz)
            if not neighbor["blocked"]:
                approaches.append(neighbor["y_world"])
        if len(approaches) == 1 and round(approaches[0]) == y:
            slope, offset = quantize_bw2_height_plane(x, z, y)
            struct.pack_into("<HH", out, 4 + 8 * (z * CHUNK_TILES + x), slope << 2, offset)
    return bytes(out)


def audit_entity_walkability(
    sec1: bytes,
    base_bb2_sec1: bytes,
    entities_blob: bytes,
    chunk_origin_x: int,
    chunk_origin_z: int,
    *,
    y_tolerance: float = 2.0,
) -> EntityAuditReport:
    """Audit every Base BB2 warp, NPC actor, trigger, and BG event inside a 32x32 chunk.

    Flags:
      - `critical`: walkable -> blocked on an NPC, trigger, or walkable warp tile;
        or door/wall-warp collision semantics flipping from blocked <-> walkable.
      - `warning`: warp vertical elevation drift exceeding `y_tolerance` (BW2's
        `CheckWarpPositionMatch` checks `warpY - 2 <= playerY <= warpY + 2`).
      - `info`: blocked -> walkable change on a BG interaction/sign tile or non-blocking class drift.
    """
    entities = parse_bw2_entities(entities_blob)
    drifts: list[EntityDrift] = []

    # Chunk-wide collision parity and median vertical datum offset.
    y_deltas: list[float] = []
    col_matches = 0
    for tz in range(CHUNK_TILES):
        for tx in range(CHUNK_TILES):
            nt = decode_bw2_sec1_tile(sec1, tx, tz)
            bt = decode_bw2_sec1_tile(base_bb2_sec1, tx, tz)
            y_deltas.append(nt["y_world"] - bt["y_world"])
            if nt["blocked"] == bt["blocked"]:
                col_matches += 1
    median_y_delta = float(statistics.median(y_deltas)) if y_deltas else 0.0
    col_match_pct = 100.0 * col_matches / CHUNK_TILE_COUNT

    def _in_chunk(gx: int, gz: int) -> tuple[int, int] | None:
        lx = gx - chunk_origin_x
        lz = gz - chunk_origin_z
        if 0 <= lx < CHUNK_TILES and 0 <= lz < CHUNK_TILES:
            return lx, lz
        return None

    checked_bg = 0
    for ev in entities["bg_events"]:
        if ev["is_rail"]:
            continue
        loc = _in_chunk(ev["x"], ev["z"])
        if loc is None:
            continue
        checked_bg += 1
        lx, lz = loc
        bt = decode_bw2_sec1_tile(base_bb2_sec1, lx, lz)
        nt = decode_bw2_sec1_tile(sec1, lx, lz)
        if not bt["blocked"] and nt["blocked"]:
            drifts.append(
                EntityDrift(
                    kind="bg_event",
                    index=ev["index"],
                    local_x=lx,
                    local_z=lz,
                    global_x=ev["x"],
                    global_z=ev["z"],
                    severity="warning",
                    reason="bg_event tile changed walkable->blocked",
                    base_tile_type=bt["tile_type"],
                    new_tile_type=nt["tile_type"],
                    expected_y=float(ev["y"]),
                    new_y=nt["y_world"],
                )
            )
        elif bt["blocked"] and not nt["blocked"]:
            drifts.append(
                EntityDrift(
                    kind="bg_event",
                    index=ev["index"],
                    local_x=lx,
                    local_z=lz,
                    global_x=ev["x"],
                    global_z=ev["z"],
                    severity="info",
                    reason="bg_event tile changed blocked->walkable",
                    base_tile_type=bt["tile_type"],
                    new_tile_type=nt["tile_type"],
                    expected_y=float(ev["y"]),
                    new_y=nt["y_world"],
                )
            )

    checked_npcs = 0
    for npc in entities["npcs"]:
        if npc["is_rail"]:
            continue
        loc = _in_chunk(npc["x"], npc["z"])
        if loc is None:
            continue
        checked_npcs += 1
        lx, lz = loc
        bt = decode_bw2_sec1_tile(base_bb2_sec1, lx, lz)
        nt = decode_bw2_sec1_tile(sec1, lx, lz)
        if not bt["blocked"] and nt["blocked"]:
            drifts.append(
                EntityDrift(
                    kind="npc",
                    index=npc["index"],
                    local_x=lx,
                    local_z=lz,
                    global_x=npc["x"],
                    global_z=npc["z"],
                    severity="critical",
                    reason="npc tile changed walkable->blocked",
                    base_tile_type=bt["tile_type"],
                    new_tile_type=nt["tile_type"],
                    new_y=nt["y_world"],
                )
            )

    checked_warps = 0
    for warp in entities["warps"]:
        if warp["is_rail"]:
            continue
        any_in_chunk = False
        for dz in range(warp["height"]):
            for dx in range(warp["width"]):
                gx = warp["x"] + dx
                gz = warp["z"] + dz
                loc = _in_chunk(gx, gz)
                if loc is None:
                    continue
                any_in_chunk = True
                lx, lz = loc
                bt = decode_bw2_sec1_tile(base_bb2_sec1, lx, lz)
                nt = decode_bw2_sec1_tile(sec1, lx, lz)
                if bt["blocked"] != nt["blocked"]:
                    reason = (
                        "warp tile changed walkable->blocked"
                        if not bt["blocked"]
                        else "warp tile changed blocked->walkable (door/wall warp mismatch)"
                    )
                    drifts.append(
                        EntityDrift(
                            kind="warp",
                            index=warp["index"],
                            local_x=lx,
                            local_z=lz,
                            global_x=gx,
                            global_z=gz,
                            severity="critical",
                            reason=reason,
                            base_tile_type=bt["tile_type"],
                            new_tile_type=nt["tile_type"],
                            expected_y=float(warp["world_y"]),
                            new_y=nt["y_world"],
                        )
                    )
                if abs(nt["y_world"] - float(warp["world_y"])) > y_tolerance:
                    drifts.append(
                        EntityDrift(
                            kind="warp",
                            index=warp["index"],
                            local_x=lx,
                            local_z=lz,
                            global_x=gx,
                            global_z=gz,
                            severity="warning",
                            reason=(
                                f"warp elevation drift: new_y={nt['y_world']:.1f} "
                                f"vs warp_y={warp['world_y']} (tol={y_tolerance})"
                            ),
                            base_tile_type=bt["tile_type"],
                            new_tile_type=nt["tile_type"],
                            expected_y=float(warp["world_y"]),
                            new_y=nt["y_world"],
                        )
                    )
        if any_in_chunk:
            checked_warps += 1

    checked_triggers = 0
    for trig in entities["triggers"]:
        if trig["is_rail"]:
            continue
        any_in_chunk = False
        for dz in range(trig["height"]):
            for dx in range(trig["width"]):
                gx = trig["x"] + dx
                gz = trig["z"] + dz
                loc = _in_chunk(gx, gz)
                if loc is None:
                    continue
                any_in_chunk = True
                lx, lz = loc
                bt = decode_bw2_sec1_tile(base_bb2_sec1, lx, lz)
                nt = decode_bw2_sec1_tile(sec1, lx, lz)
                if not bt["blocked"] and nt["blocked"]:
                    drifts.append(
                        EntityDrift(
                            kind="trigger",
                            index=trig["index"],
                            local_x=lx,
                            local_z=lz,
                            global_x=gx,
                            global_z=gz,
                            severity="critical",
                            reason="trigger tile changed walkable->blocked",
                            base_tile_type=bt["tile_type"],
                            new_tile_type=nt["tile_type"],
                            expected_y=float(trig["y"]),
                            new_y=nt["y_world"],
                        )
                    )
        if any_in_chunk:
            checked_triggers += 1

    return EntityAuditReport(
        chunk_origin_x=chunk_origin_x,
        chunk_origin_z=chunk_origin_z,
        checked_bg=checked_bg,
        checked_npcs=checked_npcs,
        checked_warps=checked_warps,
        checked_triggers=checked_triggers,
        critical_count=sum(1 for d in drifts if d.severity == "critical"),
        warning_count=sum(1 for d in drifts if d.severity == "warning"),
        info_count=sum(1 for d in drifts if d.severity == "info"),
        median_y_delta=median_y_delta,
        collision_match_pct=round(col_match_pct, 2),
        drifts=drifts,
    )


# ---------------------------------------------------------------------------
# High-level chunk conversion helper
# ---------------------------------------------------------------------------


def convert_hgss_chunk(
    stem_path: Path,
    *,
    nsbtx_path: Path | None = None,
    y_shift_world: float = 0.0,
    props: bytes = b"\x00\x00\x00\x00",
    strip_embedded_tex: bool = True,
    shift_model_y: bool = True,
) -> dict:
    """Convert an HGSS chunk stem (`<dir>/<name>.{nsbmd,per,bdhc,bld}`) into a BW2 WB chunk."""
    bmd_path = stem_path.with_suffix(".nsbmd")
    per_path = stem_path.with_suffix(".per")
    bdhc_path = stem_path.with_suffix(".bdhc")
    bld_path = stem_path.with_suffix(".bld")

    raw_bmd = bmd_path.read_bytes()
    per_grid = parse_hgss_per(per_path.read_bytes())
    height_grid = parse_hgss_bdhc(bdhc_path.read_bytes()) if bdhc_path.is_file() else None
    bld_records = parse_hgss_bld(bld_path.read_bytes()) if bld_path.is_file() else []

    model_bmd = strip_bmd0_tex0(raw_bmd) if strip_embedded_tex else raw_bmd
    if shift_model_y and abs(y_shift_world) >= 1e-9:
        model_bmd = shift_bmd0_y(model_bmd, y_shift_world)

    sec1 = translate_per_to_bw2_sec1(per_grid, height_grid, y_shift_world=y_shift_world)
    wb_chunk = pack_bw2_wb_chunk(
        model_bmd, sec1, props=props, strip_embedded_tex=False
    )
    unpacked_bmd, unpacked_sec1, unpacked_props = unpack_bw2_wb_chunk(wb_chunk)

    # Auto-resolve Area_<N>.nsbtx from sibling .pdsmap if not explicitly provided.
    resolved_nsbtx = nsbtx_path
    if resolved_nsbtx is None:
        parts = stem_path.name.rsplit("_", 2)
        if len(parts) == 3 and parts[1].isdigit() and parts[2].isdigit():
            pdsmap = stem_path.parent / f"{parts[0]}.pdsmap"
            if pdsmap.is_file():
                area_map = parse_pdsmap_areas(pdsmap)
                aid = area_map.get((int(parts[1]), int(parts[2])))
                if aid is not None:
                    cand = stem_path.parent / f"Area_{aid}.nsbtx"
                    if cand.is_file():
                        resolved_nsbtx = cand

    tex_report: TextureVerificationResult | None = None
    if resolved_nsbtx is not None and resolved_nsbtx.is_file():
        tex_report = verify_nsbmd_textures(unpacked_bmd, resolved_nsbtx.read_bytes())

    return {
        "stem": str(stem_path),
        "wb_chunk": wb_chunk,
        "nsbmd": unpacked_bmd,
        "sec1": unpacked_sec1,
        "props": unpacked_props,
        "raw_nsbmd_bytes": len(raw_bmd),
        "packed_bmd_bytes": len(unpacked_bmd),
        "wb_chunk_bytes": len(wb_chunk),
        "bld_record_count": len(bld_records),
        "nsbtx_path": str(resolved_nsbtx) if resolved_nsbtx else None,
        "texture_verification": tex_report,
    }


# ---------------------------------------------------------------------------
# CLI subcommands
# ---------------------------------------------------------------------------


def _load_bb2_rom(rom_arg: str | None):
    import ndspy.rom  # type: ignore[import-untyped]
    from tools.workspace import find_boundless_black2

    rom_path = Path(rom_arg) if rom_arg else find_boundless_black2()
    if rom_path is None or not rom_path.is_file():
        raise FileNotFoundError("Could not locate boundless_black2.nds (pass --rom PATH)")
    return rom_path, ndspy.rom.NintendoDSRom.fromFile(str(rom_path))


def cmd_inspect_bb2(args: argparse.Namespace) -> int:
    import ndspy.narc  # type: ignore[import-untyped]

    rom_path, rom = _load_bb2_rom(args.rom)
    maps = ndspy.narc.NARC(rom.getFileByName("a/0/0/8")).files
    mats = ndspy.narc.NARC(rom.getFileByName("a/0/0/9")).files
    zdata = ndspy.narc.NARC(rom.getFileByName("a/0/1/2")).files[0]
    areas = rom.getFileByName("a/0/1/3")
    texs = ndspy.narc.NARC(rom.getFileByName("a/0/1/4")).files
    ents = ndspy.narc.NARC(rom.getFileByName("a/1/2/6")).files

    result: dict = {
        "rom": str(rom_path),
        "counts": {
            "zones": len(zdata) // 48,
            "chunks": len(maps),
            "matrices": len(mats),
            "areas": len(areas) // 10,
            "textures": len(texs),
            "entities": len(ents),
        },
    }

    if args.chunk is not None:
        ch = bytes(maps[args.chunk])
        bmd, sec1, props = unpack_bw2_wb_chunk(ch)
        req_t, req_p = extract_bmd0_material_bindings(bmd)
        sample_ys = [
            decode_bw2_sec1_tile(sec1, tx, tz)["y_world"]
            for tz in range(CHUNK_TILES)
            for tx in range(CHUNK_TILES)
        ]
        result["chunk"] = {
            "id": args.chunk,
            "total_bytes": len(ch),
            "bmd_bytes": len(bmd),
            "sec1_bytes": len(sec1),
            "props_bytes": len(props),
            "prop_count": struct.unpack_from("<I", props, 0)[0],
            "required_textures": req_t,
            "required_palettes": req_p,
            "y_min": round(min(sample_ys), 2),
            "y_max": round(max(sample_ys), 2),
            "y_median": round(statistics.median(sample_ys), 2),
        }

    if args.zone is not None:
        rec = zdata[args.zone * 48 : (args.zone + 1) * 48]
        area_id, mat_id = struct.unpack_from("<HH", rec, 2)
        ent_id = struct.unpack_from("<H", rec, 22)[0]
        pb, tex_id, _, is_ext = struct.unpack_from("<HHHB", areas, area_id * 10)
        parsed_ent = (
            parse_bw2_entities(bytes(ents[ent_id]))
            if ent_id < len(ents)
            else {"bg_events": [], "npcs": [], "warps": [], "triggers": []}
        )
        result["zone"] = {
            "id": args.zone,
            "area_id": area_id,
            "texture_bank_id": tex_id,
            "is_exterior": bool(is_ext),
            "matrix_id": mat_id,
            "entities_id": ent_id,
            "entity_counts": {k: len(v) for k, v in parsed_ent.items()},
        }

    print(json.dumps(result, indent=2))
    return 0


def cmd_convert_chunk(args: argparse.Namespace) -> int:
    stem = Path(args.stem)
    if stem.suffix:
        stem = stem.with_suffix("")
    res = convert_hgss_chunk(
        stem,
        nsbtx_path=Path(args.nsbtx) if args.nsbtx else None,
        y_shift_world=args.y_shift,
        strip_embedded_tex=not args.keep_embedded_tex,
    )
    if args.output:
        Path(args.output).write_bytes(res["wb_chunk"])
    summary = {
        "stem": res["stem"],
        "raw_nsbmd_bytes": res["raw_nsbmd_bytes"],
        "packed_bmd_bytes": res["packed_bmd_bytes"],
        "sec1_bytes": len(res["sec1"]),
        "wb_chunk_bytes": res["wb_chunk_bytes"],
        "bld_record_count": res["bld_record_count"],
        "nsbtx_path": res["nsbtx_path"],
        "texture_verification": (
            asdict(res["texture_verification"])
            if res["texture_verification"] is not None
            else None
        ),
        "output": args.output,
    }
    print(json.dumps(summary, indent=2))
    if res["texture_verification"] is not None and not res["texture_verification"].ok:
        return 1
    return 0


def cmd_verify_vertical_slice(args: argparse.Namespace) -> int:
    import ndspy.narc  # type: ignore[import-untyped]

    hg_root = Path(args.hg_root)
    _, rom = _load_bb2_rom(args.rom)
    maps = ndspy.narc.NARC(rom.getFileByName("a/0/0/8")).files
    ents = ndspy.narc.NARC(rom.getFileByName("a/1/2/6")).files

    # Verified Johto vertical-slice targets: 2 Overworld + 1 Cave chunk matched to Base BB2.
    slices = [
        {
            "label": "Johto Overworld: New Bark Town",
            "stem": hg_root / "Maps/Overworld/HGRT-OW-v1_21_12",
            "bb2_chunk_id": 1217,
            "bb2_entities_id": 641,
            "origin_x": 6 * 32,
            "origin_z": 7 * 32,
        },
        {
            "label": "Johto Overworld: Route 29 West",
            "stem": hg_root / "Maps/Overworld/HGRT-OW-v1_18_12",
            "bb2_chunk_id": 1204,
            "bb2_entities_id": 640,
            "origin_x": 3 * 32,
            "origin_z": 7 * 32,
        },
        {
            "label": "Johto Cave: Dark Cave (0,0)",
            "stem": hg_root / "Maps/Caves/HGRT-Caves-v1_00_03",
            "bb2_chunk_id": 2020,
            "bb2_entities_id": 838,
            "origin_x": 0,
            "origin_z": 0,
        },
    ]

    report_items = []
    all_ok = True
    for item in slices:
        base_chunk = bytes(maps[item["bb2_chunk_id"]])
        _, base_sec1, base_props = unpack_bw2_wb_chunk(base_chunk)
        ent_blob = bytes(ents[item["bb2_entities_id"]])

        # Pass 1: native HGSS datum (`y_shift_world = 0.0`)
        conv_native = convert_hgss_chunk(item["stem"], props=base_props)
        audit_native = audit_entity_walkability(
            conv_native["sec1"],
            base_sec1,
            ent_blob,
            item["origin_x"],
            item["origin_z"],
        )

        # Pass 2: Base-BB2 datum-aligned (`y_shift_world = -median_y_delta`)
        datum_shift = -audit_native.median_y_delta
        conv_aligned = convert_hgss_chunk(
            item["stem"], props=base_props, y_shift_world=datum_shift
        )
        audit_aligned = audit_entity_walkability(
            conv_aligned["sec1"],
            base_sec1,
            ent_blob,
            item["origin_x"],
            item["origin_z"],
        )

        tv = conv_aligned["texture_verification"]
        tex_ok = tv is not None and tv.ok
        wb_ok = (
            conv_aligned["wb_chunk"][:2] == b"WB"
            and len(conv_aligned["sec1"]) == BW2_SEC1_SIZE
            and conv_aligned["nsbmd"][:4] == b"BMD0"
        )
        if not (tex_ok and wb_ok):
            all_ok = False

        report_items.append(
            {
                "label": item["label"],
                "stem": str(item["stem"]),
                "bb2_chunk_id": item["bb2_chunk_id"],
                "bb2_entities_id": item["bb2_entities_id"],
                "wb_valid": wb_ok,
                "raw_nsbmd_bytes": conv_aligned["raw_nsbmd_bytes"],
                "stripped_bmd_bytes": conv_aligned["packed_bmd_bytes"],
                "wb_chunk_bytes": conv_aligned["wb_chunk_bytes"],
                "sec1_bytes": len(conv_aligned["sec1"]),
                "hgss_bld_records": conv_aligned["bld_record_count"],
                "bb2_base_props": struct.unpack_from("<I", base_props, 0)[0],
                "nsbtx": conv_aligned["nsbtx_path"],
                "textures_ok": tex_ok,
                "required_textures": len(tv.required_textures) if tv else 0,
                "required_palettes": len(tv.required_palettes) if tv else 0,
                "missing_textures": tv.missing_textures if tv else [],
                "missing_palettes": tv.missing_palettes if tv else [],
                "native_datum_audit": {
                    "median_y_delta": audit_native.median_y_delta,
                    "collision_match_pct": audit_native.collision_match_pct,
                    "checked_warps": audit_native.checked_warps,
                    "checked_npcs": audit_native.checked_npcs,
                    "checked_triggers": audit_native.checked_triggers,
                    "checked_bg": audit_native.checked_bg,
                    "critical_drifts": audit_native.critical_count,
                    "warning_drifts": audit_native.warning_count,
                },
                "aligned_datum_audit": {
                    "applied_y_shift": datum_shift,
                    "median_y_delta": audit_aligned.median_y_delta,
                    "collision_match_pct": audit_aligned.collision_match_pct,
                    "checked_warps": audit_aligned.checked_warps,
                    "checked_npcs": audit_aligned.checked_npcs,
                    "checked_triggers": audit_aligned.checked_triggers,
                    "checked_bg": audit_aligned.checked_bg,
                    "critical_drifts": audit_aligned.critical_count,
                    "warning_drifts": audit_aligned.warning_count,
                    "drifts": [asdict(d) for d in audit_aligned.drifts],
                },
            }
        )

    print(json.dumps({"ok": all_ok, "slices": report_items}, indent=2))
    return 0 if all_ok else 1


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description="Convert HGSS (Heartfelt-Gold) maps into BW2 'WB' chunks and audit entities."
    )
    sub = p.add_subparsers(dest="command", required=True)

    p_ins = sub.add_parser("inspect-bb2", help="Inspect Base BB2 Johto chunks, zones, and entities.")
    p_ins.add_argument("--rom", default=None, help="Path to boundless_black2.nds")
    p_ins.add_argument("--chunk", type=int, default=None, help="Chunk ID in a/0/0/8")
    p_ins.add_argument("--zone", type=int, default=None, help="Zone ID in a/0/1/2")
    p_ins.set_defaults(func=cmd_inspect_bb2)

    p_conv = sub.add_parser("convert-chunk", help="Convert one HGSS chunk stem into a BW2 WB chunk.")
    p_conv.add_argument("stem", help="Path to HGSS chunk stem (with or without extension)")
    p_conv.add_argument("--nsbtx", default=None, help="Optional Area_*.nsbtx path")
    p_conv.add_argument("--y-shift", type=float, default=0.0, help="Vertical datum shift in world units")
    p_conv.add_argument("--output", "-o", default=None, help="Write packed WB chunk binary to path")
    p_conv.add_argument("--keep-embedded-tex", action="store_true", help="Do not strip embedded TEX0")
    p_conv.set_defaults(func=cmd_convert_chunk)

    p_vs = sub.add_parser(
        "verify-vertical-slice",
        help="Convert and validate Johto Overworld + Cave chunks against Base BB2.",
    )
    p_vs.add_argument(
        "--hg-root",
        default=str(ROOT / "build/upstream/heartfelt-gold"),
        help="Path to cloned Heartfelt-Gold repo",
    )
    p_vs.add_argument("--rom", default=None, help="Path to boundless_black2.nds")
    p_vs.set_defaults(func=cmd_verify_vertical_slice)
    return p


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
