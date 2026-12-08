ObjC.import('Vision'); ObjC.import('AppKit');
function run(argv){
  var out=[];
  argv.forEach(function(p){
    out.push('### '+p);
    var req=$.VNRecognizeTextRequest.alloc.init;
    req.recognitionLevel=0; req.usesLanguageCorrection=false;
    req.recognitionLanguages=$(['vi-VT','en-US']);
    var h=$.VNImageRequestHandler.alloc.initWithURLOptions($.NSURL.fileURLWithPath(p),$.NSDictionary.dictionary);
    h.performRequestsError($([req]),null);
    var res=req.results, items=[];
    for(var i=0;i<res.count;i++){var o=res.objectAtIndex(i); var b=o.boundingBox;
      items.push({y:b.origin.y+b.size.height/2,x:b.origin.x,t:o.topCandidates(1).objectAtIndex(0).string.js});}
    items.sort(function(a,b){return Math.abs(a.y-b.y)>0.012? b.y-a.y : a.x-b.x;});
    items.forEach(function(it){out.push(it.t);});
  });
  return out.join('\n');
}
