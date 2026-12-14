(() => {
  if (window.scBridgeMotionCleanup) window.scBridgeMotionCleanup();
  const figure = document.querySelector('.bridge-visual');
  if (!figure) return;
  const image = figure.querySelector('img.bridge-art');
  if (image) {
    const bytes = Uint8Array.from(atob(image.src.split(',')[1]), c => c.charCodeAt(0));
    const svg = new DOMParser().parseFromString(new TextDecoder().decode(bytes), 'image/svg+xml').documentElement;
    image.replaceWith(document.importNode(svg, true));
  }
  const button = figure.querySelector('.motion-toggle');
  const preference = window.matchMedia('(prefers-reduced-motion: reduce)');
  let visible = false;
  let paused = false;
  const update = () => {
    figure.classList.toggle('motion-running', visible && !document.hidden && !paused && !preference.matches);
    button.hidden = preference.matches;
    button.textContent = paused ? '播放动画' : '暂停动画';
    button.setAttribute('aria-pressed', String(paused));
  };
  const toggle = () => { paused = !paused; update(); };
  const observer = new IntersectionObserver(entries => {
    visible = entries[0].isIntersecting;
    update();
  }, {threshold: .15});
  observer.observe(figure);
  button.addEventListener('click', toggle);
  document.addEventListener('visibilitychange', update);
  preference.addEventListener('change', update);
  update();
  window.scBridgeMotionCleanup = () => {
    observer.disconnect();
    button.removeEventListener('click', toggle);
    document.removeEventListener('visibilitychange', update);
    preference.removeEventListener('change', update);
  };
})();
