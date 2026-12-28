// Run by teamsfmt/macclip.py on macOS, as: osascript -l JavaScript setclip.js /abs/message.html /abs/message.txt -- it empties the clipboard and puts the first file on it as HTML and the second as plain text.
ObjC.import('AppKit');
function run(argv) {
  const rd = p => $.NSString.stringWithContentsOfFileEncodingError(p, $.NSUTF8StringEncoding, null);
  const html = rd(argv[0]), text = rd(argv[1]);
  if (html.isNil() || text.isNil()) throw new Error('input not readable as UTF-8');
  const pb = $.NSPasteboard.generalPasteboard;
  pb.clearContents;
  const a = pb.setStringForType(html, $.NSPasteboardTypeHTML);
  const b = pb.setStringForType(text, $.NSPasteboardTypeString);
  if (!a || !b) throw new Error('pasteboard refused the data');
  return 'changeCount ' + pb.changeCount;
}
