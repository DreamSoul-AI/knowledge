// Offline lifecycle tests. Never ask the OS to capture a real window.
const test = require("node:test");
const assert = require("node:assert/strict");
const vm = require("node:vm");
const { readFileSync } = require("node:fs");
const { join } = require("node:path");
const html = readFileSync(join(__dirname, "../../skills/product/aios-ux-draft/scripts/record.html"), "utf8");
const source = html.split("<script>")[1].split("</script>")[0];

function fixture(surface) {
  const elements = {};
  const track = { readyState: "live", getSettings: () => ({displaySurface: surface}),
                  stop() { this.readyState = "ended"; } };
  const stream = { getVideoTracks: () => [track], getTracks: () => [track] };
  const state = { elements, track };
  const mediaDevices = { async getDisplayMedia(opts) {
    state.opts = opts;
    if (surface === "cancel") throw {name:"NotAllowedError"};
    return stream;
  }};
  class Recorder {
    static isTypeSupported(type) { return type.startsWith("video/webm"); }
    start() { state.started = true; this.state = "recording"; }
    stop() {
      this.state = "inactive";
      this.ondataavailable({data:new Blob(["demo"])});
      this.onstop();
    }
  }
  const doc = {getElementById: id => elements[id] ??= {pause(){},hidden:true},
               body:{classList:{add(){},remove(){}}}};
  vm.runInNewContext(source, {navigator:{mediaDevices}, document:doc,
    MediaRecorder:Recorder,window:{MediaRecorder:Recorder,addEventListener(){}},
    URL:{createObjectURL:()=>"blob:clip"},Blob,performance,
    setInterval(){},clearInterval(){},setTimeout(fn,ms){state.limit={fn,ms}},clearTimeout(){}});
  return state;
}

for (const surface of ["monitor","window",undefined,"cancel"]) {
  test("no recording for " + surface, async () => {
    const f=fixture(surface);
    await f.elements.start.onclick();
    assert.equal(f.opts.audio,false);
    assert.ok(!f.started && f.elements.save.hidden && !f.elements.start.disabled);
    if(surface!=="cancel") assert.equal(f.track.readyState,"ended");
  });
}
for (const stop of ["button","browser","timeout"]) {
  test("tab recording stops via " + stop, async () => {
    const f=fixture("browser");
    assert.ok(!f.opts);
    await f.elements.start.onclick();
    assert.equal(f.limit.ms,180000);
    assert.ok(f.started);
    if(stop==="button") f.elements.stop.onclick();
    if(stop==="browser") f.track.onended();
    if(stop==="timeout") f.limit.fn();
    assert.equal(f.track.readyState,"ended");
    assert.equal(f.elements.player.src,"blob:clip");
    assert.match(f.elements.save.download,/\.webm$/);
    assert.ok(!f.elements.save.hidden);
  });
}
