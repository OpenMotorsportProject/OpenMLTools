// Local extraction only. Rust interprets the text independently of the Python parser.
import Foundation
import PDFKit
import CryptoKit

let data = try Data(contentsOf: URL(fileURLWithPath: CommandLine.arguments[1]))
let hash = SHA256.hash(data: data).map { String(format: "%02x", $0) }.joined()
guard hash == "d15c67c3325766d67f79f02fbe79a87d8a7ddf49f111a3a403a8ae0ebe93a970",
      let document = PDFDocument(data: data), document.pageCount == 17 else {
    FileHandle.standardError.write(Data("Expected the pinned 17-page report.\n".utf8))
    exit(1)
}
print((0..<document.pageCount).map { document.page(at: $0)?.string ?? "" }
      .joined(separator: "\u{c}"), terminator: "")
