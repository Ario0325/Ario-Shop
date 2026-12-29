/*!
 * Ario Shop — storefront interaction layer
 * Vanilla JS, no dependencies. Every module is progressive enhancement:
 * without it the pages still render, navigate, and submit.
 */
(function () {
    "use strict";

    var doc = document;
    var root = doc.documentElement;
    var FA = ["۰", "۱", "۲", "۳", "۴", "۵", "۶", "۷", "۸", "۹"];
    var reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)");

    var $ = function (sel, ctx) { return (ctx || doc).querySelector(sel); };
    var $$ = function (sel, ctx) { return Array.prototype.slice.call((ctx || doc).querySelectorAll(sel)); };
    var on = function (el, ev, fn, opts) { if (el) el.addEventListener(ev, fn, opts || false); };
    var clamp = function (n, a, b) { return Math.min(b, Math.max(a, n)); };
    var toFa = function (v) { return String(v).replace(/\d/g, function (d) { return FA[+d]; }); };
    var esc = function (s) {
        return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) {
            return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
        });
    };
    var debounce = function (fn, wait) {
        var t;
        return function () {
            var args = arguments, ctx = this;
            clearTimeout(t);
            t = setTimeout(function () { fn.apply(ctx, args); }, wait);
        };
    };

    var store = {
        get: function (k) { try { return localStorage.getItem(k); } catch (e) { return null; } },
        set: function (k, v) { try { localStorage.setItem(k, v); } catch (e) {} },
        del: function (k) { try { localStorage.removeItem(k); } catch (e) {} },
        sget: function (k) { try { return sessionStorage.getItem(k); } catch (e) { return null; } },
        sset: function (k, v) { try { sessionStorage.setItem(k, v); } catch (e) {} }
    };

    /* ----------------------------------------------------------------------
       Instant unlock (skeleton-first loading replaces the blocking splash).
       Also cleans legacy classes/nodes if restored from bfcache or cache.
       ---------------------------------------------------------------------- */
    function initPreloader() {
        root.classList.remove("is-preloading");
        root.classList.add("is-preloaded");
        var pre = doc.getElementById("ar-preloader");
        if (pre && pre.parentNode) pre.parentNode.removeChild(pre);
        var page = doc.getElementById("ar-page");
        if (page) page.removeAttribute("inert");
        store.sset("ar-loaded", "1");
        doc.dispatchEvent(new CustomEvent("ar:preloaded"));
    }

    /* ----------------------------------------------------------------------
       Theme
       ---------------------------------------------------------------------- */
    function paintTheme(theme) {
        root.setAttribute("data-theme", theme);
        var meta = doc.querySelector('meta[name="theme-color"]');
        if (meta) meta.setAttribute("content", theme === "dark" ? "#191418" : "#e8e3df");
        $$("[data-ar-theme-toggle]").forEach(function (btn) {
            var isDark = theme === "dark";
            btn.setAttribute("aria-pressed", isDark ? "true" : "false");
            btn.setAttribute("aria-label", isDark ? "فعال کردن حالت روشن" : "فعال کردن حالت تاریک");
            btn.setAttribute("title", isDark ? "حالت روشن" : "حالت تاریک");
        });
        var themeMeta = doc.querySelector('meta[name="color-scheme"]');
        if (themeMeta) themeMeta.setAttribute("content", theme === "dark" ? "dark" : "light");
    }

    function initTheme() {
        var saved = store.get("ar-theme");
        var theme = root.getAttribute("data-theme") || saved ||
            (window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light");
        paintTheme(theme);

        /* Track the intended theme separately from the DOM: paintTheme runs
           inside the View Transition callback on the next frame, so two very
           fast taps must still flip twice instead of reading the stale attr. */
        var current = theme === "dark" ? "dark" : "light";
        var vtToken = 0;
        var switchTheme = function (next, trigger) {
            var apply = function () {
                paintTheme(next);
                store.set("ar-theme", next);
            };
            if (!doc.startViewTransition || reduceMotion.matches) {
                apply();
                return;
            }
            var rect = trigger && trigger.getBoundingClientRect ? trigger.getBoundingClientRect() : null;
            var x = rect ? rect.left + rect.width / 2 : window.innerWidth / 2;
            var y = rect ? rect.top + rect.height / 2 : 0;
            var radius = Math.hypot(Math.max(x, window.innerWidth - x), Math.max(y, window.innerHeight - y));
            var token = ++vtToken;
            root.classList.add("ar-theme-vt");
            var vt;
            try {
                vt = doc.startViewTransition(apply);
            } catch (err) {
                root.classList.remove("ar-theme-vt");
                apply();
                return;
            }
            var done = function () {
                if (token === vtToken) root.classList.remove("ar-theme-vt");
            };
            if (vt.ready && vt.ready.then) {
                vt.ready.then(function () {
                    if (token !== vtToken) return;
                    /* clip-path on the snapshot pseudo-element is composited
                       by the GPU: one layer, no layout/paint work per frame. */
                    root.animate(
                        { clipPath: ["circle(0px at " + x + "px " + y + "px)", "circle(" + radius.toFixed(1) + "px at " + x + "px " + y + "px)"] },
                        { duration: 560, easing: "cubic-bezier(.16, 1, .3, 1)", fill: "both", pseudoElement: "::view-transition-new(root)" }
                    );
                }).catch(function () {});
            }
            if (vt.finished && vt.finished.then) vt.finished.then(done, done);
            else setTimeout(done, 800);
        };

        $$("[data-ar-theme-toggle]").forEach(function (btn) {
            on(btn, "click", function () {
                var next = current === "dark" ? "light" : "dark";
                current = next;
                switchTheme(next, btn);
                toast("info", next === "dark" ? "حالت تاریک فعال شد" : "حالت روشن فعال شد", "", { duration: 2400 });
            });
        });

        var mq = window.matchMedia("(prefers-color-scheme: dark)");
        var follow = function (e) {
            if (!store.get("ar-theme")) {
                current = e.matches ? "dark" : "light";
                paintTheme(current);
            }
        };
        if (mq.addEventListener) mq.addEventListener("change", follow);
    }

    /* ----------------------------------------------------------------------
       Scroll lock + focus-managed layers (drawers, search, modals)
       ---------------------------------------------------------------------- */
    var layers = [];
    var scrollLocked = false;
    var FOCUSABLE = "a[href], area[href], button:not([disabled]), input:not([disabled]):not([type=hidden]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex='-1'])";

    function focusables(el) {
        return $$(FOCUSABLE, el).filter(function (n) {
            return n.offsetWidth > 0 || n.offsetHeight > 0 || n.getClientRects().length > 0;
        });
    }

    function lockScroll(lock) {
        if (lock === scrollLocked) return;
        scrollLocked = lock;
        if (lock) {
            var sw = window.innerWidth - root.clientWidth;
            doc.body.style.overflow = "hidden";
            if (sw > 0) doc.body.style.paddingInlineEnd = sw + "px";
        } else {
            doc.body.style.overflow = "";
            doc.body.style.paddingInlineEnd = "";
        }
    }

    function setPageInert(inert) {
        var page = doc.getElementById("ar-page");
        if (!page) return;
        if (inert) page.setAttribute("inert", "");
        else page.removeAttribute("inert");
    }

    function openLayer(el, trigger) {
        if (!el) return;
        var isModal = el.classList.contains("ar-modal");
        if (layers.length) closeLayer(layers[layers.length - 1].el, true);

        layers.push({ el: el, trigger: trigger || doc.activeElement, isModal: isModal });
        root.classList.add("ar-layer-open");

        el.classList.add("is-open");
        el.setAttribute("aria-hidden", "false");
        if (trigger && trigger.hasAttribute("aria-expanded")) trigger.setAttribute("aria-expanded", "true");
        if (!isModal) {
            var ov = doc.getElementById("ar-overlay");
            if (ov) {
                ov.hidden = false;
                requestAnimationFrame(function () { ov.classList.add("is-open"); });
            }
        }

        setPageInert(true);
        lockScroll(true);

        var auto = el.querySelector("[data-ar-autofocus]") || focusables(el)[0];
        if (auto) setTimeout(function () {
            try { auto.focus({ preventScroll: true }); } catch (e) { auto.focus(); }
        }, 90);

        el.dispatchEvent(new CustomEvent("ar:open"));
    }

    function closeLayer(el, keepInert) {
        if (!el) return;
        var idx = -1;
        for (var i = 0; i < layers.length; i++) if (layers[i].el === el) idx = i;
        if (idx === -1) return;

        var entry = layers.splice(idx, 1)[0];
        el.classList.remove("is-open");
        el.setAttribute("aria-hidden", "true");
        if (entry.trigger && entry.trigger.hasAttribute("aria-expanded")) entry.trigger.setAttribute("aria-expanded", "false");

        if (!entry.isModal) {
            var stillOpen = layers.some(function (l) { return !l.isModal; });
            if (!stillOpen) {
                var ov = doc.getElementById("ar-overlay");
                if (ov) {
                    ov.classList.remove("is-open");
                    setTimeout(function () {
                        if (!ov.classList.contains("is-open")) ov.hidden = true;
                    }, 240);
                }
            }
        }

        if (!keepInert && !layers.length) {
            setPageInert(false);
            lockScroll(false);
            root.classList.remove("ar-layer-open");
        }

        if (entry.trigger && entry.trigger.focus) {
            try { entry.trigger.focus({ preventScroll: true }); } catch (e) {}
        }
        el.dispatchEvent(new CustomEvent("ar:close"));
    }

    function topLayer() { return layers[layers.length - 1]; }

    /* Clear any transient skeleton / loading state (bfcache, back button,
       aborted navigation, offline bail-out). Never enables buttons that were
       disabled for business reasons. */
    function clearLoadingStates() {
        root.classList.remove("ar-nav-loading");
        $$(".is-loading").forEach(function (el) {
            el.classList.remove("is-loading");
            el.removeAttribute("aria-busy");
            if (el.hasAttribute("data-ar-loading-btn")) {
                el.disabled = false;
                el.removeAttribute("data-ar-loading-btn");
            }
        });
        $$("form[data-submitting]").forEach(function (form) {
            delete form.dataset.submitting;
            form.removeAttribute("aria-busy");
        });
        $$(".ar-plp__main.is-skeleton-loading").forEach(function (main) {
            main.classList.remove("is-skeleton-loading");
            main.removeAttribute("aria-busy");
            $$(".ar-prodgrid--skeleton", main).forEach(function (sk) {
                if (sk.parentNode) sk.parentNode.removeChild(sk);
            });
            $$("[data-ar-catalog-status]", main).forEach(function (s) {
                if (s.parentNode) s.parentNode.removeChild(s);
            });
        });
    }

    function initLayers() {
        doc.addEventListener("click", function (e) {
            var opener = e.target.closest("[data-ar-open]");
            if (opener) {
                e.preventDefault();
                openLayer(doc.getElementById(opener.getAttribute("data-ar-open")), opener);
                return;
            }

            var closer = e.target.closest("[data-ar-close]");
            if (closer) {
                e.preventDefault();
                var id = closer.getAttribute("data-ar-close");
                var target = id ? doc.getElementById(id) : closer.closest(".ar-drawer, .ar-searchpanel, .ar-modal");
                if (!target && topLayer()) target = topLayer().el;
                closeLayer(target);
                return;
            }

            var overlay = e.target.closest("#ar-overlay");
            if (overlay) {
                if (topLayer()) closeLayer(topLayer().el);
                return;
            }

            var modal = e.target.closest(".ar-modal");
            if (modal && e.target === modal) closeLayer(modal);
        });

        on(doc, "keydown", function (e) {
            if (e.key === "Escape") {
                if (layers.length) {
                    e.preventDefault();
                    closeLayer(topLayer().el);
                    return;
                }
                closeAllMega(true);
            }

            if (e.key === "Tab" && layers.length) {
                var el = topLayer().el;
                var items = focusables(el);
                if (!items.length) { e.preventDefault(); return; }
                var first = items[0];
                var last = items[items.length - 1];
                var current = doc.activeElement;
                if (e.shiftKey && (current === first || !el.contains(current))) {
                    e.preventDefault();
                    last.focus();
                } else if (!e.shiftKey && current === last) {
                    e.preventDefault();
                    first.focus();
                }
            }
        });

        on(window, "pageshow", function (e) {
            var navEntry = null;
            try {
                navEntry = performance.getEntriesByType && performance.getEntriesByType("navigation")[0];
            } catch (err) {}
            var restored = e.persisted || (navEntry && navEntry.type === "back_forward");
            if (!restored) return;

            clearLoadingStates();

            if (e.persisted) {
                var pre = doc.getElementById("ar-preloader");
                if (pre && pre.parentNode) pre.parentNode.removeChild(pre);
                root.classList.remove("is-preloading");
                root.classList.add("is-preloaded");
                layers = [];
                root.classList.remove("ar-layer-open");
                setPageInert(false);
                lockScroll(false);
            }

            /* bfcache restores the old DOM, including a cart snapshot that may
               predate the last add-to-cart. Mark the panels stale and re-read
               the live cart so the badge and dropdown match the session. */
            $$("[data-ar-cart-panel]").forEach(function (panel) {
                panel.setAttribute("data-stale", "1");
            });
            var drop = doc.getElementById("ar-cartdrop");
            if (drop && drop._arClose) drop._arClose(false);
            syncCartState();
        });
    }

    /* ----------------------------------------------------------------------
       Header: sticky bar with compact state + back to top
       ---------------------------------------------------------------------- */
    function initHeader() {
        var header = $(".ar-header");
        var compact = false;
        var ticking = false;
        var compactAfter = 44;

        var setCompact = function (value) {
            if (compact === value) return;
            compact = value;
            header.classList.toggle("is-compact", value);
            root.classList.toggle("is-hdr-compact", value);
        };

        if (header) {
            on(window, "scroll", function () {
                if (ticking) return;
                ticking = true;
                requestAnimationFrame(function () {
                    setCompact((window.scrollY || 0) > compactAfter);
                    ticking = false;
                });
            }, { passive: true });
            setCompact((window.scrollY || 0) > compactAfter);
        }

        var top = doc.getElementById("scroll-top");
        if (top) {
            var topTicking = false;
            on(window, "scroll", function () {
                if (topTicking) return;
                topTicking = true;
                requestAnimationFrame(function () {
                    top.classList.toggle("is-visible", window.scrollY > 760);
                    topTicking = false;
                });
            }, { passive: true });

            on(top, "click", function () {
                window.scrollTo({ top: 0, behavior: reduceMotion.matches ? "auto" : "smooth" });
            });

            var footer = doc.querySelector(".ar-footer");
            if (footer && "IntersectionObserver" in window) {
                new IntersectionObserver(function (entries) {
                    top.classList.toggle("is-footerview", entries[0].isIntersecting);
                }, { threshold: 0 }).observe(footer);
            }
        }

        var progress = $("[data-ar-scroll-progress]");
        if (progress) {
            var pTicking = false;
            /* Cache the scrollable span; reading scrollHeight inside the scroll
               frame would force a layout on every tick. */
            var maxScroll = 0;
            var measure = function () { maxScroll = doc.documentElement.scrollHeight - window.innerHeight; };
            var paintProgress = function () {
                var ratio = maxScroll > 0 ? Math.min(Math.max((window.scrollY || 0) / maxScroll, 0), 1) : 0;
                progress.style.transform = "scaleX(" + ratio + ")";
            };
            on(window, "scroll", function () {
                if (pTicking) return;
                pTicking = true;
                requestAnimationFrame(function () {
                    paintProgress();
                    pTicking = false;
                });
            }, { passive: true });
            on(window, "resize", function () { measure(); paintProgress(); });
            on(window, "load", function () { measure(); paintProgress(); });
            if ("ResizeObserver" in window) {
                new ResizeObserver(function () { measure(); paintProgress(); }).observe(doc.body);
            }
            measure();
            paintProgress();
        }
    }

    /* ----------------------------------------------------------------------
       Search shortcut (Ctrl/Cmd + K)
       ---------------------------------------------------------------------- */
    function initSearchShortcut() {
        var input = doc.getElementById("arOmniSearch");
        if (!input) return;

        on(doc, "keydown", function (e) {
            if (!(e.ctrlKey || e.metaKey) || String(e.key).toLowerCase() !== "k") return;
            e.preventDefault();

            var form = input.closest(".ar-omni");
            if (form && window.getComputedStyle(form).display !== "none") {
                input.focus();
                input.select();
                return;
            }
            openLayer(
                doc.getElementById("ar-search"),
                doc.querySelector('[data-ar-open="ar-search"]')
            );
        });
    }

    /* ----------------------------------------------------------------------
       Product shelves (native scroll-snap)
       ---------------------------------------------------------------------- */
    function initScroller(track, prev, next, step) {
        if (!track) return;
        var rtl = window.getComputedStyle(track).direction === "rtl";

        var move = function (dir) {
            track.scrollBy({ left: dir * (rtl ? -1 : 1) * step, behavior: reduceMotion.matches ? "auto" : "smooth" });
        };
        on(next, "click", function () { move(1); });
        on(prev, "click", function () { move(-1); });

        var update = function () {
            var max = Math.max(0, track.scrollWidth - track.clientWidth);
            var x = Math.abs(track.scrollLeft);
            if (prev) prev.disabled = x < 4;
            if (next) next.disabled = x > max - 4;
        };
        on(track, "scroll", debounce(update, 90), { passive: true });
        on(window, "resize", debounce(update, 150));
        update();
    }

    function initShelves() {
        $$("[data-ar-shelf]").forEach(function (track) {
            var rootEl = track.closest("[data-ar-shelf-root]") || track.parentNode;
            initScroller(
                track,
                $("[data-ar-shelf-prev]", rootEl),
                $("[data-ar-shelf-next]", rootEl),
                Math.max(240, Math.round(track.clientWidth * 0.7))
            );
        });
    }

    /* ----------------------------------------------------------------------
       Mega menu
       ---------------------------------------------------------------------- */
    function closeAllMega(focusTrigger) {
        $$(".ar-mega.is-open").forEach(function (mega) {
            mega.classList.remove("is-open");
            var btn = doc.querySelector('[data-ar-mega-toggle="' + mega.id + '"]');
            if (btn) {
                btn.setAttribute("aria-expanded", "false");
                if (focusTrigger) btn.focus();
            }
        });
    }

    function initMega() {
        $$("[data-ar-mega-toggle]").forEach(function (btn) {
            var mega = doc.getElementById(btn.getAttribute("data-ar-mega-toggle"));
            if (!mega) return;
            on(btn, "click", function (e) {
                e.preventDefault();
                var willOpen = !mega.classList.contains("is-open");
                closeAllMega();
                if (willOpen) {
                    mega.classList.add("is-open");
                    btn.setAttribute("aria-expanded", "true");
                }
            });
        });

        on(doc, "click", function (e) {
            if (!e.target.closest(".ar-mega") && !e.target.closest("[data-ar-mega-toggle]")) closeAllMega();
        });
    }

    /* ----------------------------------------------------------------------
       Mobile submenus
       ---------------------------------------------------------------------- */
    function initSubmenus() {
        $$("[data-ar-submenu-toggle]").forEach(function (btn) {
            var sub = doc.getElementById(btn.getAttribute("data-ar-submenu-toggle"));
            if (!sub) return;
            on(btn, "click", function (e) {
                e.preventDefault();
                var open = sub.hasAttribute("hidden");
                btn.setAttribute("aria-expanded", open ? "true" : "false");
                if (open) {
                    sub.removeAttribute("hidden");
                    void sub.offsetHeight;
                    sub.classList.add("is-open");
                } else {
                    sub.classList.remove("is-open");
                    setTimeout(function () {
                        if (!sub.classList.contains("is-open")) sub.setAttribute("hidden", "");
                    }, 240);
                }
            });
        });
    }

    /* ----------------------------------------------------------------------
       Tabs
       ---------------------------------------------------------------------- */
    function initTabs() {
        $$("[data-ar-tabs]").forEach(function (tabs) {
            var wrap = tabs.closest("[data-ar-tabwrap]") || tabs.parentNode;
            var buttons = $$("[data-ar-tab]", tabs);
            if (!buttons.length) return;
            var rtl = window.getComputedStyle(tabs).direction === "rtl";

            var activate = function (name, focus) {
                buttons.forEach(function (btn) {
                    var selected = btn.getAttribute("data-ar-tab") === name;
                    btn.classList.toggle("is-active", selected);
                    btn.setAttribute("aria-selected", selected ? "true" : "false");
                    btn.tabIndex = selected ? 0 : -1;
                    if (selected && focus) btn.focus();
                });
                $$("[data-ar-panel]", wrap).forEach(function (panel) {
                    var selected = panel.getAttribute("data-ar-panel") === name;
                    panel.hidden = !selected;
                    panel.classList.toggle("is-active", selected);
                });
            };

            buttons.forEach(function (btn, i) {
                on(btn, "click", function (e) {
                    e.preventDefault();
                    activate(btn.getAttribute("data-ar-tab"));
                });
                on(btn, "keydown", function (e) {
                    /* In RTL the visual "next" tab sits to the left. */
                    var dir = e.key === "ArrowLeft" ? (rtl ? 1 : -1)
                        : e.key === "ArrowRight" ? (rtl ? -1 : 1) : 0;
                    if (!dir) return;
                    e.preventDefault();
                    var nextBtn = buttons[(i + dir + buttons.length) % buttons.length];
                    activate(nextButtonName(nextBtn), true);
                });
            });

            function nextButtonName(b) { return b.getAttribute("data-ar-tab"); }

            var requested = parseInt(tabs.getAttribute("data-ar-tabs-active"), 10);
            var initial = (!isNaN(requested) && buttons[requested]) ||
                buttons.filter(function (b) { return b.classList.contains("is-active"); })[0] ||
                buttons[0];
            activate(initial.getAttribute("data-ar-tab"));

            $$("[data-ar-switch-tab]", tabs).forEach(function (link) {
                on(link, "click", function (e) {
                    e.preventDefault();
                    var target = buttons[parseInt(link.getAttribute("data-ar-switch-tab"), 10)];
                    if (!target) return;
                    activate(target.getAttribute("data-ar-tab"));
                    var panel = $("[data-ar-panel='" + target.getAttribute("data-ar-tab") + "']", wrap);
                    var first = panel && $("input:not([type=hidden]):not([disabled]), select, textarea", panel);
                    if (first) first.focus({ preventScroll: true });
                });
            });
        });

        $$("[data-ar-goto-tab]").forEach(function (link) {
            on(link, "click", function (e) {
                e.preventDefault();
                var wrapId = link.getAttribute("data-ar-tab-scroll");
                var wrap = wrapId ? doc.getElementById(wrapId) : link.closest("[data-ar-tabwrap]");
                if (!wrap) return;
                var name = link.getAttribute("data-ar-goto-tab");
                var targetBtn = null;
                $$("[data-ar-tab]", wrap).forEach(function (btn) {
                    if (btn.getAttribute("data-ar-tab") === name) targetBtn = btn;
                });
                if (targetBtn) targetBtn.click();
                wrap.scrollIntoView({
                    behavior: reduceMotion.matches ? "auto" : "smooth",
                    block: "start"
                });
            });
        });
    }

    /* ----------------------------------------------------------------------
       Product gallery (snap track + thumbs + dots + zoom dialog)
       ---------------------------------------------------------------------- */
    function initGalleries() {
        $$("[data-ar-gallery]").forEach(function (gallery) {
            var track = $("[data-ar-gallery-track]", gallery);
            if (!track) return;
            var thumbs = $$("[data-ar-thumb]", gallery);
            var dots = $$("[data-ar-dot]", gallery);
            var slides = $$(".ar-gallery__slide", track);
            var rtl = window.getComputedStyle(track).direction === "rtl";

            var currentIndex = function () {
                if (!track.clientWidth) return 0;
                return clamp(Math.round(Math.abs(track.scrollLeft) / track.clientWidth), 0, slides.length - 1);
            };

            var counter = $("[data-ar-gallery-current]", gallery);
            var painted = -1;

            var paint = function (i) {
                thumbs.forEach(function (t, idx) {
                    t.classList.toggle("is-active", idx === i);
                    t.setAttribute("aria-current", idx === i ? "true" : "false");
                });
                dots.forEach(function (d, idx) {
                    d.classList.toggle("is-active", idx === i);
                    d.setAttribute("aria-current", idx === i ? "true" : "false");
                });
                if (counter && painted >= 0 && i !== painted) {
                    var nextLabel = toFa(String(i + 1));
                    if (counter.textContent !== nextLabel) {
                        counter.textContent = nextLabel;
                        if (!reduceMotion.matches) {
                            counter.classList.remove("is-swap");
                            void counter.offsetWidth;
                            counter.classList.add("is-swap");
                        }
                    }
                }
                painted = i;
            };

            paint(currentIndex());

            var goTo = function (i, smooth) {
                track.scrollTo({
                    left: (rtl ? -1 : 1) * i * track.clientWidth,
                    behavior: smooth === false || reduceMotion.matches ? "auto" : "smooth"
                });
            };

            thumbs.forEach(function (t, i) { on(t, "click", function () { goTo(i); }); });
            dots.forEach(function (d, i) { on(d, "click", function () { goTo(i); }); });
            on(track, "scroll", debounce(function () { paint(currentIndex()); }, 70), { passive: true });

            var zoomBtn = $("[data-ar-zoom-open]", gallery);
            var dialog = doc.getElementById("ar-zoom");
            if (zoomBtn && dialog) {
                var dialogImg = $("img", dialog);
                on(zoomBtn, "click", function () {
                    var slide = slides[currentIndex()];
                    var img = slide && $("img", slide);
                    if (img && dialogImg) {
                        dialogImg.src = img.getAttribute("data-full") || img.src;
                        dialogImg.alt = img.alt || "";
                    }
                    if (typeof dialog.showModal === "function") dialog.showModal();
                    else dialog.setAttribute("open", "");
                });
                $$("[data-ar-zoom-close]", dialog).forEach(function (btn) {
                    on(btn, "click", function () { dialog.close ? dialog.close() : dialog.removeAttribute("open"); });
                });
                on(dialog, "click", function (e) { if (e.target === dialog) dialog.close(); });
            }
        });
    }

    /* ----------------------------------------------------------------------
       Product variants + sticky buy bar
       ---------------------------------------------------------------------- */
    function initVariants() {
        $$("[data-ar-variant]").forEach(function (group) {
            var output = $("[data-ar-variant-output]", group);
            var radios = $$("input[type=radio]", group);
            var render = function () {
                var checked = radios.filter(function (r) { return r.checked; })[0];
                if (!checked || !output) return;
                var label = checked.getAttribute("data-label") || checked.value;
                output.textContent = label;
            };
            radios.forEach(function (radio) {
                on(radio, "change", function () {
                    render();
                    radios.forEach(function (r) {
                        var lbl = r.closest(".ar-swatch, .ar-size");
                        if (lbl) lbl.classList.toggle("is-active", r.checked);
                    });
                });
            });
            render();
        });

        var addBtn = $("[data-ar-buybar-add]");
        if (addBtn) {
            on(addBtn, "click", function () {
                var form = doc.getElementById("ar-product-form");
                if (!form) return;
                if (typeof form.requestSubmit === "function") form.requestSubmit();
                else form.submit();
            });
        }

        var buybar = $(".ar-buybar");
        var mainForm = doc.getElementById("ar-product-form");
        if (buybar && mainForm) {
            /* Surface the sticky bar only after the customer has scrolled past
               the real add-to-cart form. Showing it while the form is still
               below the fold covers the product title on short phones. A
               scroll/rAF check (not IntersectionObserver) also stays correct
               after instant jumps such as "back to top" or anchor links. */
            var buybarTick = false;
            var syncBuybar = function () {
                buybar.classList.toggle("is-visible", mainForm.getBoundingClientRect().bottom <= 0);
            };
            var queueBuybar = function () {
                if (buybarTick) return;
                buybarTick = true;
                requestAnimationFrame(function () { buybarTick = false; syncBuybar(); });
            };
            on(window, "scroll", queueBuybar, { passive: true });
            on(window, "resize", queueBuybar, { passive: true });
            syncBuybar();
        }
    }

    /* ----------------------------------------------------------------------
       Quantity steppers
       ---------------------------------------------------------------------- */
    function initQty() {
        $$("[data-ar-qty]").forEach(function (wrap) {
            if (wrap.getAttribute("data-qty-ready") === "1") return;
            wrap.setAttribute("data-qty-ready", "1");
            var input = $("[data-qty-input]", wrap);
            if (!input) return;
            var min = input.min !== "" ? +input.min : 1;
            var max = input.max !== "" ? +input.max : 99;
            var set = function (v) {
                input.value = clamp(v, min, max);
                input.dispatchEvent(new Event("change", { bubbles: true }));
            };
            var pop = function () {
                if (reduceMotion.matches) return;
                input.classList.remove("is-bump");
                void input.offsetWidth;
                input.classList.add("is-bump");
            };
            $$("[data-qty-step]", wrap).forEach(function (btn) {
                on(btn, "click", function (e) {
                    e.preventDefault();
                    set(Math.round(+input.value || min) + (+btn.getAttribute("data-qty-step")));
                    pop();
                });
            });
            on(input, "change", function () {
                var v = Math.round(+input.value || min);
                input.value = clamp(v, min, max);
            });
            /* implicit submission would pick the first submit button in the
               form, which on the cart page is the per-row "remove" button */
            on(input, "keydown", function (e) {
                if (e.key !== "Enter") return;
                var form = input.form;
                if (!form) return;
                var submit = form.querySelector("[data-ar-submit]");
                if (!submit) return;
                e.preventDefault();
                if (typeof form.requestSubmit === "function") form.requestSubmit(submit);
                else submit.click();
            });
        });
    }

    /* ----------------------------------------------------------------------
       Cart: AJAX add/remove, live badges and drawer refresh
       ---------------------------------------------------------------------- */
    function faNum(n) {
        return toFa(String(n == null ? 0 : n).replace(/\B(?=(\d{3})+(?!\d))/g, "٬"));
    }

    /* Static skeleton templates (zero user input interpolated → XSS-safe). */
    function cartSkeletonHtml() {
        var row =
            '<div class="ar-cartline-sk" aria-hidden="true">' +
                '<span class="ar-skel ar-skel--thumb"></span>' +
                '<span class="ar-cartline-sk__lines">' +
                    '<span class="ar-skel ar-skel--line ar-skel--line-lg"></span>' +
                    '<span class="ar-skel ar-skel--line ar-skel--line-sm"></span>' +
                '</span>' +
                '<span class="ar-skel ar-skel--icon"></span>' +
            '</div>';
        return '<div class="ar-cartskel" role="status" aria-label="در حال به‌روزرسانی سبد خرید">' +
            '<span class="ar-sr-only">در حال به‌روزرسانی سبد خرید…</span>' +
            row + row + row +
        '</div>';
    }

    function suggestSkeletonHtml() {
        var row =
            '<div class="ar-suggest__skrow" aria-hidden="true">' +
                '<span class="ar-skel ar-skel--thumb"></span>' +
                '<span class="ar-suggest__sklines">' +
                    '<span class="ar-skel ar-skel--line ar-skel--line-lg"></span>' +
                    '<span class="ar-skel ar-skel--line ar-skel--line-sm"></span>' +
                '</span>' +
            '</div>';
        return '<div class="ar-suggest__skeleton" role="status" aria-label="در حال جستجو">' +
            '<span class="ar-sr-only">در حال جستجو…</span>' +
            row + row + row +
        '</div>';
    }

    function markCartDrawerStale() {
        $$("[data-ar-cart-panel]").forEach(function (panel) {
            panel.setAttribute("data-stale", "1");
            var drop = panel.closest(".ar-cartdrop");
            var isOpen = panel.classList.contains("is-open") || (drop && drop.classList.contains("is-open"));
            if (isOpen && window.fetch) {
                panel.dispatchEvent(new CustomEvent("ar:refresh-cart"));
            }
        });
    }

    function syncCartState() {
        var panel = $("[data-ar-cart-panel]");
        var url = panel && panel.getAttribute("data-ar-cart-state-url");
        if (!url || !window.fetch) return;
        fetch(url, {
            headers: { "X-Requested-With": "XMLHttpRequest", "Accept": "application/json" },
            credentials: "same-origin",
            cache: "no-store"
        }).then(function (res) {
            return res.json();
        }).then(function (payload) {
            if (payload && payload.cart) applyCartPayload(payload.cart);
        }).catch(function () {});
    }

    function applyCartPayload(cart) {
        if (!cart) return;

        $$("[data-ar-cart-count]").forEach(function (el) {
            el.textContent = faNum(cart.count || 0);
            if (cart.count > 0) el.removeAttribute("hidden");
            else el.setAttribute("hidden", "");
            el.classList.remove("is-bump");
            void el.offsetWidth;
            el.classList.add("is-bump");
        });

        $$("[data-ar-cart-total]").forEach(function (el) {
            el.textContent = cart.count ? cart.total_display : "خالی است";
        });
        $$("[data-ar-cart-shipping]").forEach(function (el) {
            el.textContent = cart.shipping_display;
        });
        $$("[data-ar-cart-payable]").forEach(function (el) {
            el.textContent = cart.total_payable_display;
        });

        var live = $("[data-ar-cart-live]");
        if (live) {
            live.textContent = cart.count
                ? faNum(cart.count) + " کالا در سبد خرید"
                : "سبد خرید خالی است";
        }

        paintShipping(cart);
        paintCartSummary(cart);
        markCartDrawerStale();
    }

    function paintShipping(cart) {
        $$("[data-ar-ship]").forEach(function (ship) {
            var free = !!cart.is_free_shipping;
            ship.classList.toggle("is-done", free);

            var truck = $("[data-ar-ship-truck]", ship);
            var check = $("[data-ar-ship-check]", ship);
            if (truck) truck.hidden = free;
            if (check) check.hidden = !free;

            var text = $("[data-ar-ship-text]", ship);
            if (text) {
                if (free) {
                    text.textContent = "ارسال این سفارش رایگان است.";
                } else {
                    text.innerHTML = "<b>" + esc(cart.free_shipping_remaining_display) +
                        "</b> دیگر تا ارسال رایگان";
                }
            }

            var bar = $("[data-ar-ship-bar]", ship);
            if (bar) {
                var pct = clamp(cart.free_shipping_percent || 0, 0, 100);
                bar.style.setProperty("--ar-progress", pct + "%");
                bar.style.setProperty("--ar-progress-ratio", String(pct / 100));
                bar.setAttribute("aria-valuenow", String(pct));
            }
        });
    }

    function paintCartSummary(cart) {
        var set = function (selector, text) {
            $$(selector).forEach(function (el) { el.textContent = text; });
        };
        set("[data-ar-summary-subtotal]", cart.total_display);
        set("[data-ar-summary-shipping]", cart.shipping_display);
        set("[data-ar-summary-payable]", cart.total_payable_display);

        var discount = $("[data-ar-summary-discount]");
        if (discount) discount.textContent = "− " + cart.discount_display;
        var row = $("[data-ar-summary-discount-row]");
        if (row) row.hidden = !cart.discount;
    }

    function flashAdded(btn) {
        if (!btn || btn.dataset.arAdded === "1") return;
        var original = btn.innerHTML;
        btn.dataset.arAdded = "1";
        btn.classList.add("is-added");
        btn.innerHTML = '<i class="icon-check" aria-hidden="true"></i><span>اضافه شد</span>';
        setTimeout(function () {
            if (btn.dataset.arAdded !== "1") return;
            btn.innerHTML = original;
            btn.classList.remove("is-added");
            delete btn.dataset.arAdded;
        }, 1600);
    }

    function cartFetch(url, form) {
        return fetch(url, {
            method: "POST",
            body: new FormData(form),
            headers: { "X-Requested-With": "XMLHttpRequest", "Accept": "application/json" },
            credentials: "same-origin"
        }).then(function (res) {
            return res.json().then(function (payload) {
                return { status: res.status, payload: payload };
            });
        });
    }

    function initCartAjax() {
        if (!window.fetch || !window.FormData) return;

        var lastBuybarTap = 0;
        on(doc, "click", function (e) {
            if (e.target && e.target.closest && e.target.closest("[data-ar-buybar-add]")) {
                lastBuybarTap = Date.now();
            }
        }, true);

        on(doc, "submit", function (e) {
            var form = e.target.closest("[data-ar-cart-add]");
            if (!form) return;
            if (form.dataset.arBusy === "1") { e.preventDefault(); return; }

            e.preventDefault();
            form.dataset.arBusy = "1";

            var targets = [];
            var addTarget = function (b) {
                if (b && b.tagName === "BUTTON" && targets.indexOf(b) === -1) targets.push(b);
            };
            addTarget(form.querySelector("[data-ar-add-btn]"));
            addTarget(e.submitter);
            if (Date.now() - lastBuybarTap < 800) addTarget(doc.querySelector("[data-ar-buybar-add]"));

            targets.forEach(function (b) {
                b.classList.add("is-loading");
                b.setAttribute("aria-busy", "true");
                b.setAttribute("data-ar-loading-btn", "1");
                b.disabled = true;
            });

            cartFetch(form.action, form).then(function (out) {
                var payload = out.payload || {};
                if (payload.cart) applyCartPayload(payload.cart);

                if (payload.ok) {
                    targets.forEach(flashAdded);
                    var notice = payload.notice || {};
                    toast(notice.level === "warning" ? "warning" : "success", "سبد خرید",
                        notice.text || "محصول به سبد خرید اضافه شد.");
                } else if (out.status === 409) {
                    targets.forEach(flashAdded);
                    toast("warning", "موجودی محدود", payload.message || "تعداد درخواستی موجود نیست.");
                } else {
                    toast("danger", "افزودن نشد", payload.message || "این محصول قابل افزودن نیست.");
                }

                doc.dispatchEvent(new CustomEvent("ar:cart:updated", { detail: payload }));
            }).catch(function () {
                toast("danger", "خطای ارتباط", "سبد به‌روزرسانی نشد؛ اتصال اینترنت را بررسی کنید.");
            }).then(function () {
                form.dataset.arBusy = "0";
                targets.forEach(function (b) {
                    b.classList.remove("is-loading");
                    b.removeAttribute("aria-busy");
                    b.disabled = false;
                    b.removeAttribute("data-ar-loading-btn");
                });
            });
        });
    }

    function initCartPanels() {
        if (!window.fetch) return;

        $$("[data-ar-cart-panel]").forEach(function (panel) {
            if (panel._arCartReady) return;
            panel._arCartReady = true;

            var refresh = function () {
                var url = panel.getAttribute("data-ar-drawer-url");
                if (!url) return;
                var token = (panel._arToken || 0) + 1;
                panel._arToken = token;
                panel.setAttribute("aria-busy", "true");

                /* Mirror the cart-line geometry with skeleton rows while the
                   fresh drawer HTML arrives; restore on failure so the drawer
                   is never left blank or stuck on placeholders. */
                var previousHtml = panel.innerHTML;
                var list = panel.querySelector("[data-ar-cart-drawer-list]");
                if (list) list.innerHTML = cartSkeletonHtml();

                fetch(url, {
                    headers: { "X-Requested-With": "XMLHttpRequest", "Accept": "text/html" },
                    credentials: "same-origin",
                    cache: "no-store"
                }).then(function (res) {
                    if (!res.ok) throw new Error("cart drawer " + res.status);
                    return res.text();
                }).then(function (html) {
                    if (token !== panel._arToken) return;
                    panel.innerHTML = html;
                    panel.setAttribute("data-stale", "0");
                    panel.removeAttribute("aria-busy");
                    initQty();

                    var drop = panel.closest(".ar-cartdrop");
                    var isOpen = panel.classList.contains("is-open") || (drop && drop.classList.contains("is-open"));
                    if (isOpen) {
                        var active = doc.activeElement;
                        if (!active || active === doc.body || !panel.contains(active)) {
                            var close = $(".ar-drawer__close", panel);
                            if (close) {
                                try { close.focus({ preventScroll: true }); } catch (err) { close.focus(); }
                            }
                        }
                    }
                }).catch(function () {
                    if (token !== panel._arToken) return;
                    panel.innerHTML = previousHtml;
                    panel.setAttribute("data-stale", "1");
                    panel.removeAttribute("aria-busy");
                    initQty();
                });
            };

            on(panel, "ar:open", function () {
                if (panel.getAttribute("data-stale") === "1") refresh();
            });
            on(panel, "ar:refresh-cart", refresh);
        });

        on(doc, "submit", function (e) {
            var form = e.target.closest("[data-ar-cart-remove]");
            if (!form) return;
            if (form.dataset.arBusy === "1") { e.preventDefault(); return; }

            e.preventDefault();
            form.dataset.arBusy = "1";
            var btn = form.querySelector("button");
            if (btn) btn.disabled = true;

            cartFetch(form.action, form).then(function (out) {
                var payload = out.payload || {};
                if (payload.cart) applyCartPayload(payload.cart);
                if (payload.ok) {
                    toast("info", "سبد خرید", "محصول از سبد خرید حذف شد.");
                    /* the cart page renders its own rows: reload so they match
                       the drawer instead of showing stale quantities */
                    if (doc.querySelector("[data-ar-cart-page]")) window.location.reload();
                }
            }).catch(function () {
                toast("danger", "خطای ارتباط", "حذف محصول انجام نشد؛ دوباره تلاش کنید.");
            }).then(function () {
                form.dataset.arBusy = "0";
                if (btn) btn.disabled = false;
            });
        });
    }

    function initCartDropdown() {
        var trigger = $("[data-ar-cart-toggle]");
        var drop = doc.getElementById("ar-cartdrop");
        if (!trigger || !drop) return;

        var root = trigger.closest(".ar-cartwrap") || drop;
        var panel = $("[data-ar-cart-panel]", drop);
        var desktop = window.matchMedia ? window.matchMedia("(min-width: 993px)") : null;
        var open = false;
        var timer = null;

        var isDesktop = function () { return desktop ? desktop.matches : true; };

        var focusInto = function () {
            if (!panel) return;
            var first = $(".ar-drawer__close, a[href], button:not([disabled])", panel);
            if (first) {
                try { first.focus({ preventScroll: true }); } catch (err) { first.focus(); }
            }
        };

        var openDrop = function () {
            if (open) return;
            open = true;
            clearTimeout(timer);
            drop.hidden = false;
            void drop.offsetWidth;
            drop.classList.add("is-open");
            trigger.setAttribute("aria-expanded", "true");
            if (panel && panel.getAttribute("data-stale") === "1") {
                panel.dispatchEvent(new CustomEvent("ar:refresh-cart"));
            }
            setTimeout(focusInto, 120);
        };

        var closeDrop = function (restoreFocus) {
            if (!open) return;
            open = false;
            drop.classList.remove("is-open");
            trigger.setAttribute("aria-expanded", "false");
            clearTimeout(timer);
            timer = setTimeout(function () {
                if (!open) drop.hidden = true;
            }, 180);
            if (restoreFocus) {
                try { trigger.focus({ preventScroll: true }); } catch (err) { trigger.focus(); }
            }
        };

        on(trigger, "click", function (e) {
            e.preventDefault();
            if (isDesktop()) {
                if (open) closeDrop(true);
                else openDrop();
                return;
            }
            var drawer = doc.getElementById("ar-drawer-cart");
            if (drawer) openLayer(drawer, trigger);
        });

        on(doc, "click", function (e) {
            if (!open) return;
            if (root.contains(e.target)) return;
            closeDrop(false);
        });

        on(doc, "keydown", function (e) {
            if (e.key !== "Escape" || !open) return;
            e.preventDefault();
            closeDrop(true);
        });

        on(drop, "click", function (e) {
            if (e.target.closest("[data-ar-cartdrop-close]")) {
                e.preventDefault();
                closeDrop(true);
            }
        });

        var onModeChange = function () {
            var drawer = doc.getElementById("ar-drawer-cart");
            if (isDesktop()) {
                trigger.setAttribute("aria-controls", "ar-cartdrop");
            } else {
                trigger.setAttribute("aria-controls", drawer ? "ar-drawer-cart" : "ar-cartdrop");
                closeDrop(false);
            }
        };
        onModeChange();
        if (desktop) {
            if (desktop.addEventListener) desktop.addEventListener("change", onModeChange);
            else if (desktop.addListener) desktop.addListener(onModeChange);
        }

        drop._arClose = closeDrop;
    }

    /* ----------------------------------------------------------------------
       Cart page: live quantities, instant row removal, sticky mobile CTA
       ---------------------------------------------------------------------- */
    function initCartPage() {
        var page = $("[data-ar-cart-page]");
        if (!page || !window.fetch || !window.FormData) return;

        var qtyForm = $("[data-ar-cart-qty-form]", page);
        var emptyUrl = page.getAttribute("data-ar-cart-empty-url");
        var announce = $("[data-ar-cart-announce]", page);
        var pendingInputs = {};
        var timer = null;
        var busy = false;

        var announceText = function (text) {
            if (!announce || !text) return;
            announce.textContent = "";
            setTimeout(function () { announce.textContent = text; }, 40);
        };

        $$("[data-qty-input]", qtyForm || page).forEach(function (input) {
            input.dataset.arQty = input.value;
        });

        var sendPending = function () {
            if (!qtyForm || busy) return;
            var ids = Object.keys(pendingInputs);
            if (!ids.length) return;

            var batch = pendingInputs;
            pendingInputs = {};
            busy = true;

            var data = new FormData();
            var token = qtyForm.querySelector('input[name="csrfmiddlewaretoken"]');
            if (token) data.append("csrfmiddlewaretoken", token.value);

            var rows = [];
            ids.forEach(function (pid) {
                var input = batch[pid];
                data.append("qty_" + pid, String(input.value));
                var row = input.closest("[data-ar-cart-row]");
                if (row) {
                    row.setAttribute("aria-busy", "true");
                    rows.push(row);
                }
            });

            fetch(qtyForm.action, {
                method: "POST",
                body: data,
                headers: { "X-Requested-With": "XMLHttpRequest", "Accept": "application/json" },
                credentials: "same-origin"
            }).then(function (res) {
                return res.json();
            }).then(function (payload) {
                if (!payload || !payload.ok) throw new Error("bad response");
                if (payload.cart) applyCartPayload(payload.cart);

                (payload.updated || []).forEach(function (line) {
                    if (line.removed) return;
                    var input = doc.getElementById("qty-" + line.product_id);
                    if (input) {
                        input.value = String(line.quantity);
                        input.dataset.arQty = String(line.quantity);
                    }
                    var total = $('[data-ar-line-total="' + line.product_id + '"]');
                    if (total) total.textContent = line.line_total_display;
                    var qtyEl = $('[data-ar-line-qty="' + line.product_id + '"]');
                    if (qtyEl) qtyEl.textContent = faNum(line.quantity) + " عدد";
                });

                announceText("سبد به‌روزرسانی شد؛ مبلغ قابل پرداخت " +
                    (payload.cart ? payload.cart.total_payable_display : ""));

                if (payload.cart && payload.cart.count === 0 && emptyUrl) {
                    window.location.href = emptyUrl;
                }
            }).catch(function () {
                toast("danger", "خطای ارتباط", "تغییر تعداد ثبت نشد؛ دوباره تلاش کنید.");
                ids.forEach(function (pid) {
                    var input = batch[pid];
                    if (input && input.dataset.arQty) input.value = input.dataset.arQty;
                });
            }).then(function () {
                busy = false;
                rows.forEach(function (row) { row.removeAttribute("aria-busy"); });
            });
        };

        if (qtyForm) {
            on(qtyForm, "change", function (e) {
                var input = e.target;
                if (!input || !input.matches || !input.matches("[data-qty-input]")) return;
                var pid = (input.name || "").replace("qty_", "");
                if (!pid) return;

                if (String(input.value) === String(input.dataset.arQty)) {
                    delete pendingInputs[pid];
                    return;
                }

                pendingInputs[pid] = input;
                clearTimeout(timer);
                timer = setTimeout(sendPending, 350);
            });

            /* the visible update button is hidden with JS; keep Enter from
               reloading the page with a stale summary */
            on(qtyForm, "submit", function (e) {
                var btn = e.submitter;
                if (btn && btn.hasAttribute("data-ar-cart-remove")) return;
                e.preventDefault();
                clearTimeout(timer);
                sendPending();
            });
        }

        on(page, "submit", function (e) {
            var btn = e.submitter;
            if (!btn || !btn.hasAttribute("data-ar-cart-remove")) return;
            /* pending edits or an in-flight request: fall back to the normal
               full-page submit so quantities cannot silently desync */
            if (busy || Object.keys(pendingInputs).length) return;
            if (!btn.form) return;

            e.preventDefault();
            var row = btn.closest("[data-ar-cart-row]");
            var action = btn.formAction || btn.form.action;
            var form = btn.form;
            if (row) row.setAttribute("aria-busy", "true");

            fetch(action, {
                method: "POST",
                body: new FormData(form),
                headers: { "X-Requested-With": "XMLHttpRequest", "Accept": "application/json" },
                credentials: "same-origin"
            }).then(function (res) {
                return res.json();
            }).then(function (payload) {
                if (!payload || !payload.ok) throw new Error("remove failed");
                if (payload.cart) applyCartPayload(payload.cart);

                if (payload.cart && payload.cart.count === 0 && emptyUrl) {
                    window.location.href = emptyUrl;
                    return;
                }

                if (row && row.parentNode) {
                    row.classList.add("is-removing");
                    setTimeout(function () {
                        if (row.parentNode) row.parentNode.removeChild(row);
                    }, 220);
                }
                toast("info", "سبد خرید", "محصول از سبد خرید حذف شد.");
                announceText("محصول از سبد حذف شد؛ مبلغ قابل پرداخت " +
                    (payload.cart ? payload.cart.total_payable_display : ""));
            }).catch(function () {
                toast("danger", "خطای ارتباط", "حذف محصول انجام نشد؛ دوباره تلاش کنید.");
                if (row) row.removeAttribute("aria-busy");
            });
        });

        var checkoutForm = doc.getElementById("ar-checkout-form");
        if (checkoutForm) {
            /* A closed <details> is not rendered, so its empty required fields
               are exempt from constraint validation. Inspect them by hand,
               otherwise an empty address submits to the server. Returns the
               field to focus, or null when the form may go ahead. */
            var firstInvalidAddressField = function (form) {
                var details = $("details.ar-addressform", form);
                if (details && !details.open) {
                    var fields = $$("input, textarea", details);
                    for (var i = 0; i < fields.length; i++) {
                        var field = fields[i];
                        if (field.required && !String(field.value || "").trim()) {
                            details.open = true;
                            return field;
                        }
                    }
                    return null;
                }
                if (typeof form.checkValidity === "function" && !form.checkValidity()) {
                    return form.querySelector(":invalid");
                }
                return null;
            };

            var focusAddressField = function (form, field) {
                try { field.focus({ preventScroll: true }); } catch (err) { field.focus(); }
                if (field.scrollIntoView) field.scrollIntoView({ block: "center", behavior: reduceMotion.matches ? "auto" : "smooth" });
                if (typeof form.reportValidity === "function") form.reportValidity();
            };

            on(checkoutForm, "submit", function (e) {
                if (e.defaultPrevented) return;
                var invalid = firstInvalidAddressField(checkoutForm);
                if (!invalid) return;
                e.preventDefault();
                focusAddressField(checkoutForm, invalid);
            });

            var checkoutBtn = $("[data-ar-checkout]");
            if (checkoutBtn) {
                on(checkoutBtn, "click", function (e) {
                    var invalid = firstInvalidAddressField(checkoutForm);
                    if (!invalid) return;
                    e.preventDefault();
                    focusAddressField(checkoutForm, invalid);
                });
            }
        }
    }

    /* ----------------------------------------------------------------------
       Live search suggestions (combobox)
       ---------------------------------------------------------------------- */
    var RECENT_KEY = "ar-recent-searches";
    var PLACEHOLDER = "/static/assets/images/v2/placeholder-product.webp";

    function readRecent() {
        try {
            var list = JSON.parse(store.get(RECENT_KEY) || "[]");
            return Array.isArray(list) ? list : [];
        } catch (e) { return []; }
    }

    function writeRecent(list) {
        store.set(RECENT_KEY, JSON.stringify(list.slice(0, 6)));
    }

    function rememberSearch(q) {
        q = String(q || "").trim();
        if (!q) return;
        writeRecent([q].concat(readRecent().filter(function (item) { return item !== q; })));
    }

    function openSuggest(input, panel, html) {
        panel.innerHTML = html;
        panel.hidden = false;
        panel.removeAttribute("aria-busy");
        input.setAttribute("aria-expanded", "true");
        input.removeAttribute("aria-activedescendant");
        panel._active = -1;
    }

    function closeSuggest(input, panel) {
        panel.hidden = true;
        panel.removeAttribute("aria-busy");
        input.setAttribute("aria-expanded", "false");
        input.removeAttribute("aria-activedescendant");
        panel._active = -1;
    }

    function setActiveOption(input, panel, next) {
        var items = $$("[data-suggest-item]", panel);
        if (!items.length) return;
        next = clamp(next, -1, items.length - 1);
        items.forEach(function (item, i) {
            var active = i === next;
            item.classList.toggle("is-active", active);
            item.setAttribute("aria-selected", active ? "true" : "false");
            if (active) {
                input.setAttribute("aria-activedescendant", item.id);
                if (item.scrollIntoView) item.scrollIntoView({ block: "nearest" });
            }
        });
        panel._active = next;
        if (next === -1) input.removeAttribute("aria-activedescendant");
    }

    function suggestRecentHtml(prefix) {
        var recent = readRecent();
        if (!recent.length) return "";
        return '<div class="ar-suggest__head"><span>جستجوهای اخیر</span>' +
            '<button type="button" class="ar-suggest__clear" data-suggest-clear>پاک کردن</button></div>' +
            recent.map(function (q, i) {
                return '<div class="ar-suggest__recent">' +
                    '<button type="button" class="ar-suggest__item" role="option" aria-selected="false" ' +
                    'id="' + prefix + '-recent-' + i + '" data-suggest-item data-suggest-value="' + esc(q) + '">' +
                    '<i class="icon-clock-o" aria-hidden="true"></i><span>' + esc(q) + '</span></button>' +
                    '<button type="button" class="ar-suggest__recent-del" data-suggest-remove="' + esc(q) + '" ' +
                    'aria-label="حذف ' + esc(q) + ' از جستجوهای اخیر"><i class="icon-close" aria-hidden="true"></i></button>' +
                '</div>';
            }).join("");
    }

    function suggestResultsHtml(payload, prefix) {
        var html = "";
        var products = payload.products || [];
        var categories = payload.categories || [];

        if (products.length) {
            html += '<div class="ar-suggest__head"><span>محصولات</span></div>';
            html += products.map(function (item, i) {
                var img = item.image || PLACEHOLDER;
                var meta = item.price_display;
                if (item.rating) {
                    meta += ' · <span class="ar-suggest__rating"><i class="icon-star" aria-hidden="true"></i>' +
                        toFa(item.rating) + (item.review_count ? " (" + toFa(item.review_count) + ")" : "") + '</span>';
                }
                return '<a class="ar-suggest__item" role="option" aria-selected="false" ' +
                    'id="' + prefix + '-product-' + i + '" data-suggest-item href="' + esc(item.url) + '">' +
                    '<img class="ar-suggest__thumb" src="' + esc(img) + '" alt="" width="40" height="50" loading="lazy" decoding="async">' +
                    '<span class="ar-suggest__text"><span class="ar-suggest__name">' + esc(item.name) + '</span>' +
                    '<span class="ar-suggest__meta">' + meta + '</span></span>' +
                '</a>';
            }).join("");
        }

        if (categories.length) {
            html += '<div class="ar-suggest__head"><span>دسته‌بندی‌ها</span></div>';
            html += categories.map(function (item, i) {
                return '<a class="ar-suggest__item ar-suggest__item--cat" role="option" aria-selected="false" ' +
                    'id="' + prefix + '-category-' + i + '" data-suggest-item href="' + esc(item.url) + '">' +
                    '<i class="icon-tag" aria-hidden="true"></i>' +
                    '<span class="ar-suggest__text"><span class="ar-suggest__name">' + esc(item.name) + '</span>' +
                    '<span class="ar-suggest__meta">' + toFa(item.product_count) + ' محصول</span></span>' +
                '</a>';
            }).join("");
        }

        if (!html) {
            html = '<div class="ar-suggest__empty"><i class="icon-search" aria-hidden="true"></i>' +
                '<p>چیزی برای «' + esc(payload.query || "") + '» پیدا نشد.</p>' +
                '<a class="ar-suggest__all" href="' + esc(payload.search_url || "#") + '">مشاهدهٔ همهٔ نتایج</a></div>';
        } else if (payload.search_url) {
            html += '<a class="ar-suggest__all" href="' + esc(payload.search_url) + '">مشاهدهٔ همهٔ نتایج</a>';
        }

        return html;
    }

    function initSuggest() {
        var inputs = $$("[data-ar-suggest]");
        if (!inputs.length || !window.fetch) return;

        inputs.forEach(function (input) {
            var form = input.form;
            var url = input.getAttribute("data-ar-suggest-url");
            if (!form || !url) return;

            var panel = doc.createElement("div");
            panel.className = "ar-suggest";
            panel.id = (input.id || "ar-suggest-input") + "-panel";
            panel.setAttribute("role", "listbox");
            panel.hidden = true;
            (form.closest(".ar-omni") || form.closest(".ar-searchpanel") || form).appendChild(panel);

            input.setAttribute("role", "combobox");
            input.setAttribute("aria-autocomplete", "list");
            input.setAttribute("aria-expanded", "false");
            input.setAttribute("aria-controls", panel.id);

            var prefix = panel.id.replace(/[^a-zA-Z0-9_-]/g, "");
            var controller = null;
            var skeletonTimer = 0;

            /* Apple HIG loading guidance: start network immediately, but only
               mount a skeleton if the response takes longer than 160 ms so fast
               results never flash a placeholder. Once shown, swap cleanly. */
            var runSearch = function () {
                var q = input.value.trim();
                if (q.length < 2) {
                    clearTimeout(skeletonTimer);
                    var recentHtml = suggestRecentHtml(prefix);
                    if (recentHtml) openSuggest(input, panel, recentHtml);
                    else closeSuggest(input, panel);
                    return;
                }

                if (controller) controller.abort();
                controller = window.AbortController ? new AbortController() : null;
                var activeController = controller;
                clearTimeout(skeletonTimer);
                skeletonTimer = setTimeout(function () {
                    if (activeController.signal && activeController.signal.aborted) return;
                    if (controller !== activeController || input.value.trim() !== q) return;
                    openSuggest(input, panel, suggestSkeletonHtml());
                    panel.setAttribute("aria-busy", "true");
                }, 160);

                fetch(url + "?q=" + encodeURIComponent(q), {
                    headers: { "X-Requested-With": "XMLHttpRequest", "Accept": "application/json" },
                    credentials: "same-origin",
                    signal: activeController.signal
                }).then(function (res) {
                    clearTimeout(skeletonTimer);
                    return res.json();
                }).then(function (payload) {
                    if (controller !== activeController) return;
                    if (input.value.trim() !== q) return;
                    openSuggest(input, panel, suggestResultsHtml(payload, prefix));
                }).catch(function (err) {
                    clearTimeout(skeletonTimer);
                    if (err && err.name === "AbortError") return;
                    if (controller !== activeController) return;
                    panel.removeAttribute("aria-busy");
                    openSuggest(input, panel,
                        '<div class="ar-suggest__empty"><p>پیشنهادها در دسترس نیستند.</p>' +
                        '<a class="ar-suggest__all" href="' + esc(form.action) + '?q=' + encodeURIComponent(q) +
                        '">جستجوی مستقیم</a></div>');
                });
            };

            var debounced = debounce(runSearch, 220);

            on(input, "input", function () {
                if (input.value.trim().length < 2) {
                    clearTimeout(skeletonTimer);
                    panel.removeAttribute("aria-busy");
                    if (controller) controller.abort();
                }
                debounced();
            });

            on(input, "focus", function () {
                if (!input.value.trim()) {
                    var html = suggestRecentHtml(prefix);
                    if (html) openSuggest(input, panel, html);
                } else if (input.value.trim().length >= 2) {
                    runSearch();
                }
            });

            on(input, "keydown", function (e) {
                if (panel.hidden || !panel.innerHTML) return;
                var items = $$("[data-suggest-item]", panel);
                var active = typeof panel._active === "number" ? panel._active : -1;

                if (e.key === "ArrowDown") {
                    e.preventDefault();
                    setActiveOption(input, panel, active + 1 >= items.length ? 0 : active + 1);
                } else if (e.key === "ArrowUp") {
                    e.preventDefault();
                    setActiveOption(input, panel, active - 1 < 0 ? items.length - 1 : active - 1);
                } else if (e.key === "Home" && active !== -1) {
                    e.preventDefault();
                    setActiveOption(input, panel, 0);
                } else if (e.key === "End" && active !== -1) {
                    e.preventDefault();
                    setActiveOption(input, panel, items.length - 1);
                } else if (e.key === "Enter" && active !== -1 && items[active]) {
                    var item = items[active];
                    e.preventDefault();
                    rememberSearch(input.value);
                    if (item.tagName === "A") window.location.href = item.getAttribute("href");
                    else {
                        input.value = item.getAttribute("data-suggest-value") || "";
                        if (typeof form.requestSubmit === "function") form.requestSubmit();
                        else form.submit();
                    }
                } else if (e.key === "Escape") {
                    e.preventDefault();
                    closeSuggest(input, panel);
                }
            });

            on(input.form, "submit", function () { rememberSearch(input.value); });

            on(panel, "mousedown", function (e) {
                /* keep focus in the input while clicking a suggestion */
                e.preventDefault();
            });

            on(panel, "click", function (e) {
                var remove = e.target.closest("[data-suggest-remove]");
                if (remove) {
                    e.preventDefault();
                    e.stopPropagation();
                    var value = remove.getAttribute("data-suggest-remove");
                    writeRecent(readRecent().filter(function (item) { return item !== value; }));
                    runSearch();
                    return;
                }

                var clear = e.target.closest("[data-suggest-clear]");
                if (clear) {
                    e.preventDefault();
                    writeRecent([]);
                    closeSuggest(input, panel);
                    return;
                }

                var option = e.target.closest("[data-suggest-item]");
                if (option) rememberSearch(input.value);
            });
        });

        on(doc, "click", function (e) {
            if (e.target.closest("[data-ar-suggest]") || e.target.closest(".ar-suggest")) return;
            inputs.forEach(function (input) {
                var form = input.form;
                var panel = form && form.querySelector(".ar-suggest");
                if (panel && !panel.hidden) closeSuggest(input, panel);
            });
        });

        on(doc, "ar:close", function () {
            inputs.forEach(function (input) {
                var form = input.form;
                var panel = form && form.querySelector(".ar-suggest");
                if (panel && !panel.hidden) closeSuggest(input, panel);
            });
        });
    }

    /* ----------------------------------------------------------------------
       Skeleton catalogue transition (filters, sort, pagination)
       ---------------------------------------------------------------------- */
    var catalogLoadTimer = 0;

    function showCatalogSkeleton() {
        var main = $(".ar-plp__main");
        if (!main) return;

        root.classList.add("ar-nav-loading");
        clearTimeout(catalogLoadTimer);
        catalogLoadTimer = setTimeout(clearLoadingStates, 12000);
        if (main.classList.contains("is-skeleton-loading")) return;

        main.classList.add("is-skeleton-loading");
        main.setAttribute("aria-busy", "true");

        var grid = main.querySelector(".ar-prodgrid");
        if (grid) {
            var count = grid.children ? grid.children.length : 8;
            count = Math.max(2, Math.min(count || 8, 24));
            var card =
                '<div class="ar-skel-card" aria-hidden="true">' +
                    '<span class="ar-skel ar-skel-card__media"></span>' +
                    '<span class="ar-skel-card__body">' +
                        '<span class="ar-skel ar-skel--line ar-skel--line-lg"></span>' +
                        '<span class="ar-skel ar-skel--line ar-skel--line-sm"></span>' +
                    '</span>' +
                '</div>';
            var sk = doc.createElement("div");
            sk.className = "ar-prodgrid ar-prodgrid--skeleton";
            sk.setAttribute("aria-hidden", "true");
            sk.innerHTML = new Array(count + 1).join(card);
            grid.parentNode.insertBefore(sk, grid.nextSibling);
        }

        var status = doc.createElement("p");
        status.className = "ar-sr-only";
        status.setAttribute("role", "status");
        status.setAttribute("data-ar-catalog-status", "1");
        status.textContent = "در حال به‌روزرسانی فهرست محصولات…";
        main.appendChild(status);
    }

    /* ----------------------------------------------------------------------
       Catalogue filters: restore multi-value state + chip toggles
       ---------------------------------------------------------------------- */
    function initFilters() {
        var params = new URLSearchParams(window.location.search);
        var multi = ["brand", "size", "color"];
        var singles = ["min_price", "max_price"];
        var forms = $$("[data-ar-filter-form]");
        if (!forms.length) return;

        function badgeHosts() {
            return [
                $(".ar-filters__title"),
                $("#ar-filters .ar-drawer__title"),
                $('[data-ar-open="ar-filters"]')
            ].filter(Boolean);
        }

        function paintBadge(count) {
            badgeHosts().forEach(function (host) {
                var badge = $("[data-ar-filter-count]", host);
                if (count <= 0) {
                    if (badge) badge.hidden = true;
                    return;
                }
                if (!badge) {
                    badge = document.createElement("span");
                    badge.className = "ar-count-dot";
                    badge.setAttribute("data-ar-filter-count", "");
                    host.appendChild(badge);
                }
                badge.hidden = false;
                badge.textContent = faNum(count);
            });
        }

        function countApplied(form) {
            var count = 0;
            ["brand", "size", "color"].forEach(function (name) {
                count += $$('input[name="' + name + '"]:checked', form).length;
            });
            singles.forEach(function (name) {
                var input = $('input[name="' + name + '"]', form);
                if (input && input.value.trim() !== "") count += 1;
            });
            var available = $('input[name="available"]', form);
            if (available && available.checked) count += 1;
            var category = $('input[name="category"]:checked', form);
            if (category && category.value) count += 1;
            return count;
        }

        function syncOtherForms(source, changed) {
            forms.forEach(function (other) {
                if (other === source) return;
                $$('input[name="' + changed.name + '"]', other).forEach(function (input) {
                    if (input.type === "checkbox" && changed.type === "checkbox") {
                        if (input.value === changed.value) input.checked = changed.checked;
                    } else if (input.type === "radio" && changed.type === "radio") {
                        if (input.value === changed.value) input.checked = changed.checked;
                    } else if (changed.type === "text") {
                        input.value = changed.value;
                    }
                });
            });
        }

        forms.forEach(function (form) {
            var inputs = $$("input", form);

            multi.forEach(function (name) {
                var values = params.getAll(name);
                if (!values.length) return;
                inputs.forEach(function (input) {
                    if (input.name === name && values.indexOf(input.value) !== -1) {
                        input.checked = true;
                        var chip = input.closest(".ar-size");
                        if (chip) chip.classList.add("is-active");
                    }
                });
            });

            var available = $('input[name="available"]', form);
            if (available && params.get("available")) available.checked = true;

            singles.forEach(function (name) {
                var input = $('input[name="' + name + '"]', form);
                if (input && !input.value) input.value = params.get(name) || "";
            });

            on(form, "change", function (e) {
                var chip = e.target.closest(".ar-size");
                if (chip) chip.classList.toggle("is-active", e.target.checked);
                syncOtherForms(form, e.target);
                paintBadge(countApplied(form));
            });

            on(form, "submit", function () {
                while (layers.length) closeLayer(layers[layers.length - 1].el);
                showCatalogSkeleton();
            });
        });

        /* Pagination & filter chip navigation also transition through skeletons */
        on(doc, "click", function (e) {
            if (e.defaultPrevented || e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
            var link = e.target && e.target.closest ? e.target.closest(".ar-plp__main .pagination a, .ar-plp__main .page-link, .ar-activefilters a.ar-chip") : null;
            if (link && link.href && link.origin === window.location.origin) showCatalogSkeleton();
        });

        paintBadge(countApplied(forms[0]));
    }

    /* ----------------------------------------------------------------------
       OTP boxes -> hidden input
       ---------------------------------------------------------------------- */
    function initOtp() {
        $$("[data-ar-otp]").forEach(function (wrap) {
            var hidden = $("[data-otp-value]", wrap);
            var targetId = wrap.getAttribute("data-otp-target");
            var target = targetId ? doc.getElementById(targetId) : null;
            var inputs = $$("[data-otp-digit]", wrap);
            if (!inputs.length) return;
            if (target) target.tabIndex = -1;

            var sync = function () {
                var code = inputs.map(function (i) { return i.value.replace(/\D/g, ""); }).join("");
                if (hidden) hidden.value = code;
                if (target) target.value = code;
            };

            inputs.forEach(function (input, i) {
                on(input, "input", function () {
                    input.value = input.value.replace(/\D/g, "").slice(-1);
                    if (input.value && i < inputs.length - 1) inputs[i + 1].focus();
                    sync();
                });
                on(input, "keydown", function (e) {
                    if (e.key === "Backspace" && !input.value && i > 0) {
                        e.preventDefault();
                        inputs[i - 1].focus();
                        inputs[i - 1].value = "";
                        sync();
                    } else if (e.key === "ArrowLeft" && i < inputs.length - 1) {
                        e.preventDefault();
                        inputs[i + 1].focus();
                    } else if (e.key === "ArrowRight" && i > 0) {
                        e.preventDefault();
                        inputs[i - 1].focus();
                    }
                });
                on(input, "paste", function (e) {
                    e.preventDefault();
                    var data = (e.clipboardData || window.clipboardData).getData("text") || "";
                    var digits = data.replace(/\D/g, "").slice(0, inputs.length);
                    if (!digits) return;
                    for (var k = 0; k < digits.length && i + k < inputs.length; k++) inputs[i + k].value = digits[k];
                    inputs[Math.min(i + digits.length, inputs.length - 1)].focus();
                    sync();
                });
                on(input, "focus", function () { input.select(); });
            });

            var initialValue = (hidden && hidden.value) || (target && target.value) || "";
            if (initialValue) {
                var initial = initialValue.replace(/\D/g, "");
                inputs.forEach(function (input, i) { input.value = initial[i] || ""; });
            }
            var otpForm = wrap.closest("form");
            if (otpForm) on(otpForm, "submit", sync);
            sync();
            wrap.addEventListener("ar:reset", function () {
                inputs.forEach(function (i) { i.value = ""; });
                sync();
            });
        });
    }

    /* ----------------------------------------------------------------------
       Password visibility + strength
       ---------------------------------------------------------------------- */
    function initPasswords() {
        $$("[data-ar-pw-toggle]").forEach(function (btn) {
            var id = btn.getAttribute("data-ar-pw-toggle");
            var input = id ? doc.getElementById(id) : ($( "input", btn.closest(".ar-input-group") || btn.closest(".ar-field") || doc));
            if (!input) return;
            on(btn, "click", function () {
                var show = input.type === "password";
                input.type = show ? "text" : "password";
                btn.setAttribute("aria-pressed", show ? "true" : "false");
                btn.setAttribute("aria-label", show ? "پنهان کردن رمز" : "نمایش رمز");
                btn.classList.toggle("is-active", show);
            });
        });

        $$("[data-ar-pwmeter]").forEach(function (meter) {
            var field = meter.closest(".ar-field") || meter.parentNode;
            var input = $('input[type="password"], input[name*="password"]', field);
            if (!input) return;
            on(input, "input", function () {
                var v = input.value;
                var score = 0;
                if (v.length >= 8) score++;
                if (/[a-z]/.test(v) && /[A-Z]/.test(v)) score++;
                if (/\d/.test(v)) score++;
                if (/[^A-Za-z0-9]/.test(v)) score++;
                if (v.length > 0 && v.length < 6) score = Math.min(score, 1);
                meter.setAttribute("data-level", String(score));
            });
        });
    }

    /* ----------------------------------------------------------------------
       Inline validation
       ---------------------------------------------------------------------- */
    var MSG = {
        required: "این فیلد الزامی است.",
        email: "یک ایمیل معتبر وارد کنید.",
        number: "یک عدد معتبر وارد کنید.",
        short: "مقدار وارد شده کوتاه است.",
        mismatch: "مقدار وارد شده معتبر نیست."
    };

    function setFieldError(field, message) {
        var wrap = field.closest(".ar-field") || field.parentNode;
        wrap.classList.add("has-error");
        field.classList.add("is-invalid");
        field.setAttribute("aria-invalid", "true");

        var error = wrap.querySelector("[data-ar-error]");
        if (!error) {
            error = doc.createElement("p");
            error.className = "ar-error";
            error.setAttribute("data-ar-error", "");
            error.id = (field.id || field.name || "field") + "-error";
            wrap.appendChild(error);
        }
        error.textContent = message;

        var described = (field.getAttribute("aria-describedby") || "").split(/\s+/).filter(Boolean);
        if (described.indexOf(error.id) === -1) described.push(error.id);
        field.setAttribute("aria-describedby", described.join(" "));
    }

    function clearFieldError(field) {
        var wrap = field.closest(".ar-field") || field.parentNode;
        wrap.classList.remove("has-error");
        field.classList.remove("is-invalid");
        field.removeAttribute("aria-invalid");
        var error = wrap.querySelector("[data-ar-error]");
        if (error) error.remove();
    }

    function validateField(field) {
        if (field.disabled || field.type === "hidden" || field.hasAttribute("data-ar-skip-validation")) return true;
        if (field.checkValidity()) {
            clearFieldError(field);
            return true;
        }
        var message = field.getAttribute("data-msg");
        if (!message) {
            if (field.validity.valueMissing) message = MSG.required;
            else if (field.validity.typeMismatch && field.type === "email") message = MSG.email;
            else if (field.validity.badInput || field.validity.rangeUnderflow || field.validity.rangeOverflow) message = MSG.number;
            else if (field.validity.tooShort) message = "حداقل " + toFa(field.minLength) + " نویسه لازم است.";
            else message = MSG.mismatch;
        }
        setFieldError(field, message);
        return false;
    }

    function initValidation() {
        $$("form[data-ar-validate]").forEach(function (form) {
            form.noValidate = true;
            var fields = $$("input, select, textarea", form).filter(function (f) {
                return ["hidden", "submit", "button", "reset"].indexOf(f.type) === -1;
            });

            fields.forEach(function (field) {
                on(field, "blur", function () {
                    if (field.value !== "" || field.required) validateField(field);
                });
                on(field, "input", function () {
                    if (field.classList.contains("is-invalid")) validateField(field);
                });
            });

            on(form, "submit", function (e) {
                if (form.dataset.submitting === "1") { e.preventDefault(); return; }

                var bad = null;
                fields.forEach(function (field) {
                    if (!validateField(field) && !bad) bad = field;
                });

                var otp = form.querySelector("[data-ar-otp]");
                if (otp) {
                    var hidden = otp.querySelector("[data-otp-value]");
                    var targetId = otp.getAttribute("data-otp-target");
                    var target = targetId ? doc.getElementById(targetId) : null;
                    var otpValue = hidden ? hidden.value : (target ? target.value : "");
                    var digits = otp.querySelectorAll("[data-otp-digit]").length;
                    if (otpValue.length < digits) {
                        e.preventDefault();
                        otp.classList.add("is-invalid");
                        var empty = Array.prototype.filter.call(otp.querySelectorAll("[data-otp-digit]"), function (i) { return !i.value; })[0];
                        if (empty) empty.focus();
                        return;
                    }
                    otp.classList.remove("is-invalid");
                }

                if (bad) {
                    e.preventDefault();
                    try { bad.focus({ preventScroll: false }); } catch (err) { bad.focus(); }
                    if (bad.scrollIntoView) bad.scrollIntoView({ block: "center", behavior: reduceMotion.matches ? "auto" : "smooth" });
                    return;
                }

                form.dataset.submitting = "1";
                var btn = form.querySelector("[data-ar-submit]") || form.querySelector('button[type="submit"]');
                if (btn) {
                    btn.classList.add("is-loading");
                    btn.setAttribute("aria-busy", "true");
                }
                form.setAttribute("aria-busy", "true");
            });
        });

        on(doc, "submit", function (e) {
            var form = e.target;
            if (!form || form.tagName !== "FORM" || e.defaultPrevented) return;
            if (form.hasAttribute("data-ar-validate")) return;
            if (form.hasAttribute("data-ar-cart-add")) return;
            if (form.dataset.submitting === "1") { e.preventDefault(); return; }
            form.dataset.submitting = "1";
            var btn = e.submitter || form.querySelector("[data-ar-submit]") || form.querySelector('button[type="submit"]');
            if (btn) {
                btn.classList.add("is-loading");
                btn.setAttribute("aria-busy", "true");
            }
        });
    }

    /* ----------------------------------------------------------------------
       Persian/Arabic digits -> latin on numeric inputs (server compatibility)
       ---------------------------------------------------------------------- */
    function initDigits() {
        var selector = 'input[type="tel"], input[inputmode="numeric"], input[name*="phone"], input[name*="postal"], input[name="code"], input[id*="phone"], input[id*="postal"]';
        $$(selector).forEach(function (input) {
            on(input, "input", function () {
                var before = input.value;
                var after = before
                    .replace(/[\u06F0-\u06F9]/g, function (d) { return String(d.charCodeAt(0) - 1776); })
                    .replace(/[\u0660-\u0669]/g, function (d) { return String(d.charCodeAt(0) - 1632); });
                if (after !== before) {
                    var pos = input.selectionStart;
                    input.value = after;
                    try { input.setSelectionRange(pos, pos); } catch (e) {}
                }
            });
        });
    }

    /* ----------------------------------------------------------------------
       Toasts
       ---------------------------------------------------------------------- */
    var TOAST_ICON = {
        success: "icon-check",
        danger: "icon-close",
        warning: "icon-info-circle",
        info: "icon-info-circle"
    };

    function toastContainer() {
        var c = doc.getElementById("ar-toasts");
        if (!c) {
            c = doc.createElement("div");
            c.id = "ar-toasts";
            c.className = "ar-toasts";
            c.setAttribute("aria-live", "polite");
            c.setAttribute("aria-atomic", "false");
            doc.body.appendChild(c);
        }
        return c;
    }

    function mountToast(el) {
        var duration = parseInt(el.getAttribute("data-duration"), 10) || 6000;
        var bar = $(".ar-toast__progress", el);
        if (bar) bar.style.animationDuration = duration + "ms";

        var remaining = duration;
        var startedAt = 0;
        var timer = null;

        var dismiss = function () {
            if (!el.parentNode || el.classList.contains("is-leaving")) return;
            el.classList.add("is-leaving");
            setTimeout(function () { if (el.parentNode) el.parentNode.removeChild(el); }, 260);
        };

        var start = function () {
            startedAt = Date.now();
            timer = setTimeout(dismiss, remaining);
            if (bar) bar.style.animationPlayState = "running";
        };
        var pause = function () {
            clearTimeout(timer);
            remaining -= Date.now() - startedAt;
            if (remaining < 800) remaining = 800;
            if (bar) bar.style.animationPlayState = "paused";
        };

        on(el, "mouseenter", pause);
        on(el, "mouseleave", start);
        on(el, "focusin", pause);
        on(el, "focusout", start);
        on($("[data-ar-toast-close]", el), "click", dismiss);

        /* Enter through a transition (not keyframes) so rapid toasts retarget. */
        requestAnimationFrame(function () {
            requestAnimationFrame(function () { el.classList.add("is-in"); });
        });

        start();
    }

    function toast(type, title, text, opts) {
        opts = opts || {};
        type = TOAST_ICON[type] ? type : "info";
        var el = doc.createElement("div");
        el.className = "ar-toast ar-toast--" + type;
        el.setAttribute("role", type === "danger" ? "alert" : "status");
        el.setAttribute("data-duration", opts.duration || 6000);
        el.innerHTML =
            '<span class="ar-toast__icon" aria-hidden="true"><i class="' + TOAST_ICON[type] + '"></i></span>' +
            '<div class="ar-toast__text">' +
                (title ? "<strong>" + esc(title) + "</strong>" : "") +
                (text ? "<div>" + esc(text) + "</div>" : "") +
            "</div>" +
            '<button type="button" class="ar-toast__close" data-ar-toast-close aria-label="بستن"><i class="icon-close" aria-hidden="true"></i></button>' +
            '<span class="ar-toast__progress" aria-hidden="true"></span>';
        toastContainer().appendChild(el);
        mountToast(el);
        return el;
    }

    function initToasts() {
        $$("[data-ar-toast]").forEach(function (el) {
            el.classList.add("ar-toast");
            if (!el.getAttribute("data-duration")) el.setAttribute("data-duration", "8000");
            mountToast(el);
        });
    }

    /* ----------------------------------------------------------------------
       Reveal on scroll
       ---------------------------------------------------------------------- */
    function initReveal() {
        var items = $$("[data-ar-reveal]");
        if (!items.length) return;

        if (reduceMotion.matches || !("IntersectionObserver" in window)) {
            items.forEach(function (el) { el.classList.add("is-in"); });
            return;
        }

        var io = new IntersectionObserver(function (entries) {
            entries.forEach(function (entry) {
                if (!entry.isIntersecting) return;
                entry.target.classList.add("is-in");
                io.unobserve(entry.target);
            });
        }, { rootMargin: "0px 0px -6% 0px", threshold: 0.06 });

        /* Cards parked inside a horizontal shelf or category rail can never
           intersect the viewport on their own while scrolled out of view, so
           release the whole rail as soon as the rail itself becomes visible. */
        var railSelector = "[data-ar-shelf], .ar-cats";
        var rails = new Map();
        var ioRail = new IntersectionObserver(function (entries) {
            entries.forEach(function (entry) {
                if (!entry.isIntersecting) return;
                (rails.get(entry.target) || []).forEach(function (el) { el.classList.add("is-in"); });
                rails.delete(entry.target);
                ioRail.unobserve(entry.target);
            });
        }, { rootMargin: "0px 0px -6% 0px", threshold: 0.02 });

        /* Stagger within each group (shelf, grid, category row, hero pair)
           instead of a page-wide counter, so every row enters as one unit.
           Gaps shrink as the group goes on (non-uniform) so six cards land
           in ~150ms instead of marching in at a fixed 55ms interval. */
        var groupSelector = "[data-ar-shelf], .ar-prodgrid, .ar-cats, .ar-bento__pair, .ar-grid, .ar-split, .ar-join";
        var STAGGER_MS = [0, 42, 78, 108, 132, 150];
        items.forEach(function (el) {
            var step = 0;
            if (!el.style.getPropertyValue("--ar-delay")) {
                var explicit = el.getAttribute("data-ar-delay");
                if (explicit !== null) {
                    step = parseInt(explicit, 10) || 0;
                } else if (el.getAttribute("data-ar-reveal") === "head") {
                    step = 0;
                } else {
                    var group = el.closest(groupSelector);
                    var peers = group ? $$("[data-ar-reveal]", group).filter(function (n) {
                        return n.closest(groupSelector) === group;
                    }) : [];
                    var idx = peers.indexOf(el);
                    step = idx >= 0 ? idx : 0;
                }
                step = Math.max(0, Math.min(step, STAGGER_MS.length - 1));
                el.style.setProperty("--ar-delay", String(step));
            } else {
                step = parseInt(el.style.getPropertyValue("--ar-delay"), 10) || 0;
            }
            el.style.setProperty("--ar-delay-ms", STAGGER_MS[Math.max(0, Math.min(step, STAGGER_MS.length - 1))] + "ms");
            var rail = el.closest(railSelector);
            if (rail && rail !== el) {
                if (!rails.has(rail)) rails.set(rail, []);
                rails.get(rail).push(el);
            } else {
                io.observe(el);
            }
        });
        rails.forEach(function (list, rail) { ioRail.observe(rail); });
    }

    /* ----------------------------------------------------------------------
       Countdown (upcoming Friday, local time)
       ---------------------------------------------------------------------- */
    function nextWeekend() {
        var now = new Date();
        var day = now.getDay(); /* 0 Sun … 5 Fri, 6 Sat */
        var add = (5 - day + 7) % 7;
        var end = new Date(now.getFullYear(), now.getMonth(), now.getDate() + add, 23, 59, 59);
        if (end <= now) end.setDate(end.getDate() + 7);
        return end;
    }

    function initCountdown() {
        $$("[data-ar-countdown]").forEach(function (box) {
            var raw = box.getAttribute("data-deadline");
            var end = raw ? new Date(raw) : nextWeekend();
            if (isNaN(end.getTime())) end = nextWeekend();

            var cells = {
                d: $("[data-cd='days']", box),
                h: $("[data-cd='hours']", box),
                m: $("[data-cd='minutes']", box),
                s: $("[data-cd='seconds']", box)
            };
            var timer;
            var setCell = function (el, text) {
                if (!el || el.textContent === text) return;
                el.textContent = text;
                if (reduceMotion.matches || !el.animate) return;
                /* Web Animations on transform/opacity: zero forced reflow, zero class churn */
                el.animate(
                    [
                        { transform: "translateY(-3px)", opacity: 0.55 },
                        { transform: "translateY(0)", opacity: 1 }
                    ],
                    { duration: 240, easing: "cubic-bezier(.16, 1, .3, 1)" }
                );
            };

            var tick = function () {
                var diff = Math.max(0, end.getTime() - Date.now());
                var d = Math.floor(diff / 864e5);
                var h = Math.floor((diff % 864e5) / 36e5);
                var m = Math.floor((diff % 36e5) / 6e4);
                var s = Math.floor((diff % 6e4) / 1e3);
                var pad = function (n) { return n < 10 ? "0" + n : String(n); };
                setCell(cells.d, toFa(pad(d)));
                setCell(cells.h, toFa(pad(h)));
                setCell(cells.m, toFa(pad(m)));
                setCell(cells.s, toFa(pad(s)));
                if (diff <= 0) clearInterval(timer);
            };

            tick();
            timer = setInterval(tick, 1000);
            on(doc, "visibilitychange", function () { if (!doc.hidden) tick(); });
        });
    }

    /* ----------------------------------------------------------------------
       Newsletter promo modal
       ---------------------------------------------------------------------- */
    function initPromo() {
        var modal = doc.querySelector("[data-ar-promo]");
        if (!modal) return;

        var key = "ar-promo-dismissed";
        var last = parseInt(store.get(key) || "0", 10);
        if (last && Date.now() - last < 7 * 864e5) return;

        var mobile = !!(window.matchMedia && window.matchMedia("(max-width: 767px)").matches);
        var started = Date.now();
        var opened = false;
        var timers = [];
        var listeners = [];

        var stop = function () {
            timers.forEach(clearTimeout);
            timers = [];
            listeners.forEach(function (item) {
                item[0].removeEventListener(item[1], item[2]);
            });
            listeners = [];
        };

        var listen = function (target, type, fn, opts) {
            target.addEventListener(type, fn, opts);
            listeners.push([target, type, fn]);
        };

        var hide = $("[data-ar-promo-hide]", modal);
        on(modal, "ar:close", function () {
            stop();
            if (hide && hide.checked) store.set(key, String(Date.now()));
        });

        /* Never interrupt an open drawer, dialog or search panel. */
        var open = function () {
            if (opened) return true;
            if (layers.length) return false;
            opened = true;
            openLayer(modal);
            stop();
            return true;
        };

        var scrolledDeepEnough = function () {
            var root = doc.documentElement;
            var span = Math.max(root.scrollHeight - window.innerHeight, 1);
            var y = window.pageYOffset || root.scrollTop || 0;
            return y / span >= (mobile ? 0.55 : 0.4);
        };

        listen(window, "scroll", function () {
            if (opened || Date.now() - started < 8000) return;
            if (scrolledDeepEnough()) open();
        }, { passive: true });

        if (!mobile) {
            listen(doc, "mouseout", function (e) {
                if (opened || Date.now() - started < 12000) return;
                if (e.clientY > 0 || e.relatedTarget) return;
                open();
            });

            var fallback = function () {
                if (opened) return;
                if (!open()) timers.push(setTimeout(fallback, 10000));
            };
            timers.push(setTimeout(fallback, 30000));
        }
    }

    /* ----------------------------------------------------------------------
       Print + misc
       ---------------------------------------------------------------------- */
    function initMisc() {
        /* Scroll-hover guard (Shopify/Apple 60fps pattern): while the page is
           actively scrolling, card hover side effects (image swap, lift) stay
           paused and resume 120ms after scrolling settles. Pointer events stay
           enabled the whole time so no click or tap is ever swallowed. */
        var scrollGuardTimer = 0;
        var scrolling = false;
        on(window, "scroll", function () {
            if (!scrolling) {
                scrolling = true;
                root.classList.add("ar-scrolling");
            }
            clearTimeout(scrollGuardTimer);
            scrollGuardTimer = setTimeout(function () {
                scrolling = false;
                root.classList.remove("ar-scrolling");
            }, 120);
        }, { passive: true });

        $$("[data-ar-autosubmit]").forEach(function (field) {
            on(field, "change", function () {
                if (!field.form) return;
                showCatalogSkeleton();
                if (typeof field.form.requestSubmit === "function") field.form.requestSubmit();
                else field.form.submit();
            });
        });

        $$("[data-ar-print]").forEach(function (btn) {
            on(btn, "click", function () { window.print(); });
        });

        $$("[data-ar-copy]").forEach(function (btn) {
            on(btn, "click", function () {
                var value = btn.getAttribute("data-ar-copy");
                if (!value || !navigator.clipboard) return;
                navigator.clipboard.writeText(value).then(function () {
                    toast("success", "کپی شد", value, { duration: 2600 });
                }).catch(function () {});
            });
        });

        $$("img").forEach(function (img) {
            if (!img.hasAttribute("decoding")) img.setAttribute("decoding", "async");
        });
    }

    /* ----------------------------------------------------------------------
       Image load + shimmer
       ---------------------------------------------------------------------- */
    function initImages() {
        var hasIO = "IntersectionObserver" in window;
        $$("img[data-ar-img]").forEach(function (img) {
            var media = img.closest(".product-media");
            /* Above-the-fold cards load eagerly and paint directly. Lazy
               off-screen images never run an infinite shimmer until they come
               within 300px of the viewport — that keeps off-screen compositor
               layers and animations at zero during scrolling. */
            var eager = img.loading === "eager" || img.getAttribute("fetchpriority") === "high";
            var doneCalled = false;
            var safetyTimer = 0;
            var activated = eager || !media || !hasIO;

            function activateSkeleton() {
                if (activated || doneCalled || !media) return;
                activated = true;
                if (img.complete) { done(); return; }
                media.classList.add("is-loading");
                clearTimeout(safetyTimer);
                safetyTimer = setTimeout(done, 8000);
            }

            function done() {
                if (doneCalled) return;
                doneCalled = true;
                clearTimeout(safetyTimer);
                img.classList.add("is-ready");
                if (media) media.classList.remove("is-loading");
            }

            if (img.complete && img.naturalWidth) {
                done();
                return;
            }
            on(img, "load", done);
            on(img, "error", done);

            if (!activated) {
                var io = new IntersectionObserver(function (entries) {
                    if (entries[0].isIntersecting) {
                        io.disconnect();
                        activateSkeleton();
                    }
                }, { rootMargin: "300px 0px 300px 0px" });
                io.observe(media);
            }
        });
    }

    /* ----------------------------------------------------------------------
       Persian digits for editorial copy (CMS text keeps latin digits)
       ---------------------------------------------------------------------- */
    function initFaText() {
        $$("[data-ar-digitize]").forEach(function (host) {
            if (!/\d/.test(host.textContent)) return;
            var walker = doc.createTreeWalker(host, NodeFilter.SHOW_TEXT, null);
            var node;
            while ((node = walker.nextNode())) {
                if (/\d/.test(node.nodeValue)) node.nodeValue = toFa(node.nodeValue);
            }
        });
    }

    /* ----------------------------------------------------------------------
       Confirmation dialog for destructive forms
       ---------------------------------------------------------------------- */
    function initConfirm() {
        var modal = doc.getElementById("ar-confirm");
        if (!modal) return;

        var text = $("[data-ar-confirm-text]", modal);
        var accept = $("[data-ar-confirm-accept]", modal);
        var pending = null;

        $$("form[data-ar-confirm]").forEach(function (form) {
            on(form, "submit", function (e) {
                if (form.dataset.confirmed === "1") return;
                e.preventDefault();
                pending = form;
                if (text) text.textContent = form.getAttribute("data-ar-confirm");
                openLayer(modal, doc.activeElement);
            });
        });

        on(accept, "click", function () {
            if (!pending) return;
            var form = pending;
            pending = null;
            form.dataset.confirmed = "1";
            closeLayer(modal);
            if (typeof form.requestSubmit === "function") form.requestSubmit();
            else form.submit();
        });

        on(modal, "ar:close", function () { pending = null; });
    }

    /* ----------------------------------------------------------------------
       Boot
       ---------------------------------------------------------------------- */
    window.Ario = {
        toast: toast,
        openLayer: openLayer,
        closeLayer: closeLayer,
        toFa: toFa
    };

    initPreloader();

    var boot = function () {
        initTheme();
        initLayers();
        initConfirm();
        initHeader();
        initSearchShortcut();
        initSuggest();
        initShelves();
        initMega();
        initSubmenus();
        initTabs();
        initGalleries();
        initVariants();
        initQty();
        initCartAjax();
        initCartPanels();
        initCartDropdown();
        initCartPage();
        initFilters();
        initOtp();
        initPasswords();
        initValidation();
        initDigits();
        initFaText();
        initImages();
        initToasts();
        initReveal();
        initCountdown();
        initPromo();
        initMisc();
    };

    if (doc.readyState === "loading") on(doc, "DOMContentLoaded", boot);
    else boot();
})();
