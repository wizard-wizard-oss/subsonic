"use strict";
/* Préférences d'affichage locales : aucune écriture de compte au serveur. */
const HomeSections = (() => {
  function attach(root, key, title, expanded = () => {}) {
    root.querySelectorAll('.home-section-toggle').forEach(button => button.remove());
    const storageKey = 'home.collapsed.' + App.user.id + '.' + key;
    let collapsed = App.local.get(storageKey, false) === true;
    let head = root.querySelector('.home-rail-head, .personal-resume-details');
    if (!head) {
      head = root.querySelector('.home-section-head');
      if (!head) {
        head = App.el('header.home-section-head', {}, App.el('h2', {text: title}));
        root.prepend(head);
      }
    }
    const controls = head.querySelector('.home-rail-controls') || head;
    const button = App.el('button.icon-button.home-section-toggle', {type: 'button', onclick: () => {
      collapsed = !collapsed;
      App.local.set(storageKey, collapsed);
      draw();
      if (!collapsed) expanded();
    }});
    function draw() {
      const label = App.t(collapsed ? 'home.expand_section' : 'home.collapse_section', {title});
      root.classList.toggle('home-section-collapsed', collapsed);
      button.setAttribute('aria-expanded', String(!collapsed));
      button.setAttribute('aria-label', label);
      button.title = label;
      App.setIcon(button, collapsed ? 'down' : 'minus', 18);
    }
    controls.append(button);
    draw();
  }
  return {attach};
})();
