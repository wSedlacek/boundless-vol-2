import AppKit
import Darwin

// KERN_PROCARGS2 contains argc, the executable path, padding, argv, then envp.
// Only accept a complete environment entry, never a substring of a command.
func hasOwner(_ pid: pid_t, _ owners: Set<Data>) -> Bool {
    var mib = [CTL_KERN, KERN_PROCARGS2, pid]
    var size = 0
    guard sysctl(&mib, 3, nil, &size, nil, 0) == 0, size > 4 else { return false }
    var bytes = [UInt8](repeating: 0, count: size)
    guard sysctl(&mib, 3, &bytes, &size, nil, 0) == 0, size > 4 else { return false }
    let argc = Int(bytes.withUnsafeBytes { $0.loadUnaligned(as: Int32.self) })
    guard argc > 0, let end = bytes[4..<size].firstIndex(of: 0) else { return false }
    let args = bytes[end..<size].drop(while: { $0 == 0 })
    let fields = args.split(separator: 0, omittingEmptySubsequences: false)
    return fields.dropFirst(argc).prefix(while: { !$0.isEmpty }).contains { owners.contains(Data($0)) }
}

let owners = Set(String(decoding: FileHandle.standardInput.readDataToEndOfFile(), as: UTF8.self)
    .split(separator: "\n").map { Data("BOUNDLESS_AZAHAR_OWNER=\($0)".utf8) })
let dryRun = CommandLine.arguments.contains("--dry-run")
let executable = "/Applications/Azahar.app/Contents/MacOS/azahar"

// SDL can swallow SIGTERM. Pin escalation to the original process generation.
func tokenFor(_ pid: pid_t) -> audit_token_t? {
    var task: mach_port_t = 0
    guard task_name_for_pid(mach_task_self_, pid, &task) == KERN_SUCCESS else { return nil }
    defer { mach_port_deallocate(mach_task_self_, task) }
    var token = audit_token_t()
    var count = mach_msg_type_number_t(MemoryLayout.size(ofValue: token) / MemoryLayout<integer_t>.size)
    let result = withUnsafeMutablePointer(to: &token) {
        $0.withMemoryRebound(to: integer_t.self, capacity: Int(count)) {
            task_info(task, task_flavor_t(TASK_AUDIT_TOKEN), $0, &count)
        }
    }
    return result == KERN_SUCCESS ? token : nil
}

var targets: [(NSRunningApplication, audit_token_t)] = []
for app in NSWorkspace.shared.runningApplications where app.executableURL?.path == executable {
    let pid = app.processIdentifier
    guard !app.isTerminated, let token = tokenFor(pid), hasOwner(pid, owners) else { continue }
    print(dryRun ? "Would close" : "Closing", "Azahar pid", pid)
    if !dryRun {
        targets.append((app, token))
        _ = app.terminate()
    }
}
let deadline = Date(timeIntervalSinceNow: 3)
while targets.contains(where: { !$0.0.isTerminated }) && Date() < deadline {
    RunLoop.current.run(until: Date(timeIntervalSinceNow: 0.05))
}
var failed = false
for (app, original) in targets where !app.isTerminated && hasOwner(app.processIdentifier, owners) {
    var token = original
    let error = proc_signal_with_audittoken(&token, SIGKILL)
    if error != 0 && error != ESRCH {
        fputs("Cannot close Azahar pid \(app.processIdentifier): error \(error)\n", stderr)
        failed = true
    }
}
if failed { exit(1) }
