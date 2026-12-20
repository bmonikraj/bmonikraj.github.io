// Keeps the seek bar of post videos working on servers that ignore HTTP range requests.
//
// A browser seeks in a video by asking the server for byte ranges. GitHub Pages
// answers those, but some servers (including `zola serve`) always send the whole file,
// and then the browser marks the video as not seekable: seeking jumps back to the start.
// When that happens, the video is loaded once in full as a local blob, which always
// seeks, and playback continues where it was. Where ranges work, nothing changes.

(function () {
  function seekable(v) {
    var s = v.seekable;
    return s.length > 0 && s.end(s.length - 1) > 0;
  }

  function useBlob(v) {
    if (v.dataset.blob) return;
    v.dataset.blob = "loading";
    fetch(v.currentSrc || v.src)
      .then(function (r) {
        if (!r.ok) throw new Error(r.status);
        return r.blob();
      })
      .then(function (blob) {
        var at = v.currentTime;
        var playing = !v.paused;
        v.addEventListener("loadedmetadata", function () {
          v.currentTime = at;
          if (playing) v.play();
        }, { once: true });
        v.src = URL.createObjectURL(blob);
        v.dataset.blob = "loaded";
      })
      .catch(function () {
        v.dataset.blob = "failed";
      });
  }

  function check(v) {
    if (isFinite(v.duration) && v.duration > 0 && !seekable(v)) useBlob(v);
  }

  document.querySelectorAll(".post-video video").forEach(function (v) {
    if (v.readyState >= 1) check(v);
    v.addEventListener("loadedmetadata", function () { check(v); });
  });
})();
