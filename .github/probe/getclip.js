// osascript -l JavaScript getclip.js /abs/out.html /abs/out.txt : a separate process reads back
ObjC.import('AppKit');
function run(argv) {
  const pb = $.NSPasteboard.generalPasteboard;
  const wr = (type, path) => {
    const s = pb.stringForType(type);
    if (s.isNil()) return false;
    return s.writeToFileAtomicallyEncodingError(path, true, $.NSUTF8StringEncoding, null);
  };
  const h = wr($.NSPasteboardTypeHTML, argv[0]), t = wr($.NSPasteboardTypeString, argv[1]);
  return 'types ' + ObjC.deepUnwrap(pb.types).join(' ') + ' | html ' + h + ' text ' + t;
}
