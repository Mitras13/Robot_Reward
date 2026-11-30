(() => {
  function sync() {
    const theme = window.parent.document.documentElement.getAttribute('data-theme') || 'dark';
    document.documentElement.setAttribute('data-theme', theme);
  }
  sync();
  new MutationObserver(sync).observe(window.parent.document.documentElement, {attributes:true,attributeFilter:['data-theme']});
})();
