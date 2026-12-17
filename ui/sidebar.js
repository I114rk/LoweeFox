// Runs in a browser window, never in the content of a tab.
window.addEventListener("load", () => {
  const rail = document.getElementById("lf-rail");
  const toggle = document.getElementById("lf-toggle");
  const expand = rail.querySelector('[data-action="expand"]');
  const buttons = new Map(Array.from(rail.querySelectorAll("button"), b => [b.dataset.action, b]));
  const panels = { bookmarks: "viewBookmarksSidebar", history: "viewHistorySidebar" };
  const destinations = {
    downloads: "about:downloads",
    passwords: "about:logins",
    settings: "about:preferences",
    youtube: "https://www.youtube.com/",
    telegram: "https://web.telegram.org/",
    discord: "https://discord.com/app",
    github: "https://github.com/",
  };
  const origins = new Map(Object.values(destinations).filter(url => url.startsWith("https:"))
    .map(url => [url, new URL(url).origin]));
  const branch = Services.prefs.getBranch("loweefox.rail.");
  function layout() {
    rail.hidden = branch.getBoolPref("hidden", false);
    toggle.setAttribute("aria-expanded", String(!rail.hidden));
    toggle.title = rail.hidden ? "Показать боковую панель" : "Скрыть боковую панель";
    toggle.setAttribute("aria-label", toggle.title);
    const wide = branch.getBoolPref("expanded", false);
    rail.classList.toggle("wide", wide);
    expand.title = wide ? "Свернуть" : "Развернуть";
    expand.setAttribute("aria-label", expand.title);
    expand.setAttribute("aria-expanded", String(wide));
    expand.querySelector("span").textContent = expand.title;
  }
  function refresh() {
    const uri = gBrowser.currentURI;
    for (const [action, button] of buttons) {
      if (action === "expand") continue;
      const url = destinations[action];
      let active = false;
      if (action in panels) {
        active = SidebarController.currentID === panels[action];
        button.setAttribute("aria-pressed", String(active));
      } else if (action === "home") {
        active = ["about:newtab", "about:home"].includes(uri.spec);
      } else if (url.startsWith("about:")) {
        active = uri.specIgnoringRef === url;
      } else {
        active = uri.prePath === origins.get(url);
      }
      button.classList.toggle("active", active);
    }
  }
  toggle.addEventListener("click", () => branch.setBoolPref("hidden", !rail.hidden));
  rail.addEventListener("click", event => {
    const action = event.target.closest("button")?.dataset.action;
    if (!action) return;
    if (action === "expand") {
      branch.setBoolPref("expanded", !rail.classList.contains("wide"));
    } else if (action === "home") {
      BrowserCommands.openTab();
    } else if (action in panels) {
      SidebarController.toggle(panels[action]);
    } else if (action === "settings") {
      openPreferences();
    } else {
      const url = destinations[action];
      const local = url.startsWith("about:");
      // Reuse a service tab even if navigation changed its path. Keep each
      // container and private window separate from other browsing contexts.
      const container = Number(gBrowser.selectedTab.getAttribute("usercontextid"));
      const tab = gBrowser.tabs.find(t => {
        if (t.closing || t.hidden || Number(t.getAttribute("usercontextid")) !== container) return false;
        const uri = t.linkedBrowser.currentURI;
        return local ? uri.specIgnoringRef === url : uri.prePath === origins.get(url);
      });
      if (tab) {
        gBrowser.selectedTab = tab;
      } else {
        const open = local ? openTrustedLinkIn : openWebLinkIn;
        open(url, "tab", { userContextId: container });
      }
    }
  });
  layout();
  branch.addObserver("", layout);
  const sidebar = document.getElementById("sidebar-box");
  sidebar.addEventListener("sidebar-show", () => requestAnimationFrame(refresh));
  sidebar.addEventListener("sidebar-hide", () => requestAnimationFrame(refresh));
  const progress = { onLocationChange: refresh };
  gBrowser.addProgressListener(progress);
  gBrowser.tabContainer.addEventListener("TabSelect", refresh);
  window.addEventListener("SidebarItemChanged", refresh);
  window.addEventListener("unload", () => {
    branch.removeObserver("", layout);
    gBrowser.removeProgressListener(progress);
  }, { once: true });
  refresh();
}, { once: true });
