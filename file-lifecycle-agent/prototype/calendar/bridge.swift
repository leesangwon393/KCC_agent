import Foundation
import EventKit

struct Failure: Error { let message: String }
func fail(_ s: String) throws -> Never { throw Failure(message: s) }
func output(_ x: [String: Any]) { let d = try! JSONSerialization.data(withJSONObject: x, options: [.sortedKeys]); if let i = CommandLine.arguments.firstIndex(of: "--output"), CommandLine.arguments.count > i + 1 { try! d.write(to: URL(fileURLWithPath: CommandLine.arguments[i+1])) }; print(String(data: d, encoding: .utf8)!) }
func date(_ value: Any?) throws -> Date {
    guard let s = value as? String, let d = ISO8601DateFormatter().date(from: s) else { try fail("Use ISO8601 datetime with explicit timezone") }
    return d
}
let store = EKEventStore()
let command = CommandLine.arguments.dropFirst().first ?? "status"
func access() throws {
    guard EKEventStore.authorizationStatus(for: .event) == .fullAccess else { try fail("calendar_permission_required: run authorize and allow Calendar access in macOS") }
}
func validate(_ p: [String: Any]) throws -> (String, Date, Date, String) {
    guard let title = p["title"] as? String, !title.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty else { try fail("title required") }
    let start = try date(p["start"]), end = try date(p["end"])
    guard end > start else { try fail("end must be after start") }
    guard end.timeIntervalSince(start) <= 366 * 86400 else { try fail("event too long") }
    guard let key = p["source_key"] as? String, UUID(uuidString: key) != nil else { try fail("source_key must be a stable UUID per approved source event") }
    return (title, start, end, "kcc-agent-event:" + key.lowercased())
}
func create(_ p: [String: Any]) throws -> [String: Any] {
    let (title, start, end, marker) = try validate(p)
    guard p["confirmed"] as? Bool == true else { try fail("user confirmation required") }
    try access()
    let cal: EKCalendar
    if let id = p["calendar_id"] as? String {
        guard let c = store.calendar(withIdentifier: id), c.allowsContentModifications else { try fail("writable calendar not found") }; cal = c
    } else {
        guard let c = store.defaultCalendarForNewEvents, c.allowsContentModifications else { try fail("no writable default calendar") }; cal = c
    }
    let predicate = store.predicateForEvents(withStart: start.addingTimeInterval(-86400), end: end.addingTimeInterval(86400), calendars: [cal])
    if let existing = store.events(matching: predicate).first(where: { ($0.notes ?? "").components(separatedBy: "\n").contains(marker) }) {
        return ["status": "duplicate", "event_id": existing.eventIdentifier!]
    }
    let event = EKEvent(eventStore: store)
    event.calendar = cal; event.title = title; event.startDate = start; event.endDate = end
    event.notes = marker + "\n" + (p["notes"] as? String ?? "")
    event.location = p["location"] as? String
    try store.save(event, span: .thisEvent)
    return ["status": "created", "event_id": event.eventIdentifier!]
}
func removeEvent(_ id: String) throws {
    try access()
    guard let event = store.event(withIdentifier: id) else { try fail("event not found") }
    guard (event.notes ?? "").hasPrefix("kcc-agent-event:") else { try fail("only KCC-created events can be removed") }
    try store.remove(event, span: .thisEvent)
}
func main() throws {
    switch command {
    case "status": output(["authorization": EKEventStore.authorizationStatus(for: .event).rawValue, "full_access": EKEventStore.authorizationStatus(for: .event) == .fullAccess])
    case "authorize":
        var done = false; var granted = false; var errorMessage: String? = nil
        store.requestFullAccessToEvents { ok, error in granted = ok; errorMessage = error?.localizedDescription; done = true }
        let deadline = Date().addingTimeInterval(120)
        while !done && Date() < deadline { RunLoop.current.run(until: Date().addingTimeInterval(0.1)) }
        output(["granted": granted, "completed": done, "error": errorMessage ?? ""])
    case "calendars":
        try access(); output(["calendars": store.calendars(for: .event).filter { $0.allowsContentModifications }.map { ["id": $0.calendarIdentifier, "title": $0.title] }])
    case "preview", "create":
        let data: Data
        if let i = CommandLine.arguments.firstIndex(of: "--input"), CommandLine.arguments.count > i + 1 { data = try Data(contentsOf: URL(fileURLWithPath: CommandLine.arguments[i+1])) }
        else { data = FileHandle.standardInput.readDataToEndOfFile() }
        guard let p = try JSONSerialization.jsonObject(with: data) as? [String: Any] else { try fail("JSON object required") }
        if command == "preview" { _ = try validate(p); output(["status": "preview", "event": p, "requires_confirmation": true]) }
        else { output(try create(p)) }
    case "delete":
        guard CommandLine.arguments.count >= 4, CommandLine.arguments[3] == "--confirmed" else { try fail("delete EVENT_ID --confirmed required") }
        try removeEvent(CommandLine.arguments[2]); output(["status": "deleted"])
    case "cleanup-test":
        try access()
        let predicate = store.predicateForEvents(withStart: Date(), end: Date().addingTimeInterval(14*86400), calendars: nil)
        let tests = store.events(matching: predicate).filter { $0.title == "[KCC TEST] Python 연결 테스트 (자동 삭제)" && ($0.notes ?? "").hasPrefix("kcc-agent-event:") }
        for event in tests { try removeEvent(event.eventIdentifier!) }
        output(["removed_test_events": tests.count])
    case "smoke":
        try access()
        let start = Date().addingTimeInterval(7*86400), end = start.addingTimeInterval(300)
        let fmt = ISO8601DateFormatter()
        let p: [String: Any] = ["title": "[KCC TEST] 캘린더 연동 테스트 (자동 삭제)", "start": fmt.string(from: start), "end": fmt.string(from: end), "source_key": UUID().uuidString, "confirmed": true]
        let result = try create(p); let id = result["event_id"] as! String
        var cleaned = false
        defer { if !cleaned { try? removeEvent(id) } }
        guard store.event(withIdentifier: id) != nil else { try fail("read-back failed") }
        let duplicate = try create(p)
        guard duplicate["status"] as? String == "duplicate", duplicate["event_id"] as? String == id else { try fail("dedup failed") }
        try removeEvent(id); cleaned = true
        guard store.event(withIdentifier: id) == nil else { try fail("delete verification failed") }
        output(["status": "passed", "create": true, "read_back": true, "duplicate_prevented": true, "delete": true, "test_event_remaining": false])
    default: try fail("commands: status authorize calendars preview create delete smoke")
    }
}
do { try main() } catch { output(["status": "error", "error": (error as? Failure)?.message ?? error.localizedDescription]); exit(1) }
