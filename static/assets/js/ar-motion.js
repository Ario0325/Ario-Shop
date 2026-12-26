/*!
 * Ario Shop — motion layer (progressive enhancement)
 * Adds choreography on top of ar.js: hero parallax, count-up stats, sliding
 * nav ink, add-to-cart flight, gallery hover zoom, scroll progress ring and
 * shared-element page transitions. Everything degrades to static UI.
 */
(function () {
    "use strict";

    var doc = document;
    var root = doc.documentElement;
    var reduce = window.matchMedia("(prefers-reduced-motion: reduce)");
    var finePointer = window.matchMedia("(hover: hover) and (pointer: fine)");
    var FA = ["۰", "۱", "۲", "۳", "۴", "۵", "۶", "۷", "۸", "۹"];

    var $ = function (sel, ctx) { return (ctx || doc).querySelector(sel); };
    var $$ = function (sel, ctx) { return Array.prototype.slice.call((ctx || doc).querySelectorAll(sel)); };
    var on = function (el, ev, fn, opts) { if (el) el.addEventListener(ev, fn, opts || false); };
    var clamp = function (n, a, b) { return Math.min(b, Math.max(a, n)); };
    var toFa = function (v) {
        return String(v).replace(/\d/g, function (d) { return FA[+d]; });
    };

    /* Run once the preloader has handed the page over (or immediately when
       there is no preloader this session). */
    function whenUnlocked(fn) {
        if (!root.classList.contains("is-preloading")) { fn(); return; }

        var done = false;
        var timer = null;
        var observer = null;
        var run = function () {
            if (done || root.classList.contains("is-preloading")) return;
            done = true;
            if (observer) observer.disconnect();
            clearTimeout(timer);
            doc.removeEventListener("ar:preloaded", run);
            fn();
        };

        if ("MutationObserver" in window) {
            observer = new MutationObserver(run);
            observer.observe(root, { attributes: true, attributeFilter: ["class"] });
        }
        on(doc, "ar:preloaded", run);
        timer = setTimeout(run, 6500);
        run();
    }

    /* ----------------------------------------------------------------------
       Marquee pause control (WCAG 2.2.2)
       ---------------------------------------------------------------------- */
    function initMarqueeToggle() {
        $$("[data-ar-marquee-toggle]").forEach(function (btn) {
            var marquee = btn.closest(".ar-marquee");
            if (!marquee) return;
            on(btn, "click", function () {
                var paused = marquee.classList.toggle("is-paused");
                btn.setAttribute("aria-pressed", paused ? "true" : "false");
                btn.setAttribute("aria-label", paused ? "پخش نوار اطلاع‌رسانی" : "توقف نوار اطلاع‌رسانی");
            });
        });
    }

    /* ----------------------------------------------------------------------
       Hero parallax — pointer + a whisper of scroll, transform only
       ---------------------------------------------------------------------- */
    function initHeroParallax() {
        if (reduce.matches) return;
        var hero = $(".ar-tile--hero");
        if (!hero) return;
        var img = $(".ar-tile__img", hero);
        if (!img) return;
        var stage = hero.closest(".ar-bento") || hero.parentNode;

        var tx = 0, ty = 0, scrollY = 0;
        var frame = 0;
        var baseScale = 1.045;

        var paint = function () {
            frame = 0;
            var x = finePointer.matches ? tx * 10 : 0;
            var y = (finePointer.matches ? ty * 8 : 0) + scrollY;
            img.style.transform = "translate3d(" + x.toFixed(2) + "px," + y.toFixed(2) + "px,0) scale(" + baseScale + ")";
        };
        var schedule = function () {
            if (frame) return;
            frame = requestAnimationFrame(paint);
        };

        if (finePointer.matches && stage) {
            on(stage, "pointermove", function (e) {
                var r = hero.getBoundingClientRect();
                if (!r.width || !r.height) return;
                tx = clamp((e.clientX - (r.left + r.width / 2)) / (r.width / 2), -1, 1);
                ty = clamp((e.clientY - (r.top + r.height / 2)) / (r.height / 2), -1, 1);
                schedule();
            }, { passive: true });
            on(stage, "pointerleave", function () { tx = 0; ty = 0; schedule(); });
        }

        on(window, "scroll", function () {
            var y = window.pageYOffset || root.scrollTop || 0;
            scrollY = -clamp(y, 0, 900) * 0.032;
            schedule();
        }, { passive: true });

        paint();
    }

    /* ----------------------------------------------------------------------
       Hero stats — count up once, only when visible and unlocked
       ---------------------------------------------------------------------- */
    function initCountUp() {
        var els = $$("[data-ar-countup]");
        if (!els.length || reduce.matches || !("IntersectionObserver" in window)) return;

        whenUnlocked(function () {
            var io = new IntersectionObserver(function (entries) {
                entries.forEach(function (entry) {
                    if (!entry.isIntersecting) return;
                    io.unobserve(entry.target);
                    var el = entry.target;
                    var target = parseInt(el.getAttribute("data-ar-countup"), 10);
                    if (isNaN(target)) return;

                    var started = 0;
                    var duration = 1100;
                    var step = function (now) {
                        if (!started) started = now;
                        var t = clamp((now - started) / duration, 0, 1);
                        var eased = 1 - Math.pow(1 - t, 3);
                        el.textContent = "+" + toFa(Math.round(target * eased));
                        if (t < 1) requestAnimationFrame(step);
                    };
                    requestAnimationFrame(step);
                });
            }, { threshold: 0.45 });

            els.forEach(function (el) { io.observe(el); });
        });
    }

    /* ----------------------------------------------------------------------
       Header nav ink — one underline that glides between items
       ---------------------------------------------------------------------- */
    function initNavInk() {
        var nav = $(".ar-hdr__nav");
        if (!nav) return;
        var links = $$(":scope > a, :scope > button", nav);
        if (links.length < 2) return;

        var ink = doc.createElement("span");
        ink.className = "ar-nav-ink";
        ink.setAttribute("aria-hidden", "true");
        nav.appendChild(ink);
        nav.classList.add("has-ink");

        var active = links.filter(function (a) { return a.classList.contains("is-active"); })[0] || links[0];

        var moveTo = function (el) {
            if (!el) return;
            var nr = nav.getBoundingClientRect();
            var r = el.getBoundingClientRect();
            if (!nr.width || !r.width) { ink.classList.remove("is-on"); return; }
            var pad = 9;
            var x = r.left - nr.left + pad;
            var w = Math.max(8, r.width - pad * 2);
            ink.style.setProperty("--ink-x", x.toFixed(1) + "px");
            ink.style.setProperty("--ink-w", w.toFixed(1));
            ink.classList.add("is-on");
        };

        links.forEach(function (el) {
            on(el, "pointerenter", function () { if (finePointer.matches) moveTo(el); });
            on(el, "focus", function () { moveTo(el); });
        });
        on(nav, "pointerleave", function () { moveTo(active); });
        on(window, "resize", function () {
            requestAnimationFrame(function () { moveTo(active); });
        });

        requestAnimationFrame(function () { moveTo(active); });
        on(window, "load", function () { moveTo(active); });
    }

    /* ----------------------------------------------------------------------
       Drawer items — stagger index for the CSS cascade
       ---------------------------------------------------------------------- */
    function initDrawerIndex() {
        $$(".ar-drawer .ar-mnav").forEach(function (list) {
            $$(":scope > li", list).forEach(function (li, i) {
                li.style.setProperty("--i", String(Math.min(i, 14)));
            });
        });
    }

    /* ----------------------------------------------------------------------
       Sliding tab pill — one shared surface follows the selected tab
       ---------------------------------------------------------------------- */
    function initTabInk() {
        $$("[data-ar-tabs]").forEach(function (host) {
            var list = host.classList.contains("ar-tabs") ? host : $(".ar-tabs", host);
            if (!list) return;
            list.classList.add("ar-tabs--ink");

            var frame = 0;
            var paint = function () {
                frame = 0;
                var active = $(".ar-tab[aria-selected='true']", list) || $(".ar-tab.is-active", list);
                if (!active) return;
                var lr = list.getBoundingClientRect();
                var br = active.getBoundingClientRect();
                if (!br.width) return;
                var cs = window.getComputedStyle(list);
                var x = br.left - lr.left - (parseFloat(cs.borderLeftWidth) || 0) + list.scrollLeft;
                var y = br.top - lr.top - (parseFloat(cs.borderTopWidth) || 0) + list.scrollTop;
                list.style.setProperty("--ar-pill-x", x + "px");
                list.style.setProperty("--ar-pill-y", y + "px");
                list.style.setProperty("--ar-pill-w", br.width + "px");
                list.style.setProperty("--ar-pill-h", br.height + "px");
                if (!list.classList.contains("is-pilled")) {
                    /* First placement: reveal in place instead of sliding in from 0 */
                    void list.offsetWidth;
                    requestAnimationFrame(function () { list.classList.add("is-pilled"); });
                }
            };
            var schedule = function () {
                if (frame) return;
                frame = requestAnimationFrame(paint);
            };

            if ("MutationObserver" in window) {
                new MutationObserver(schedule).observe(list, {
                    subtree: true,
                    attributes: true,
                    attributeFilter: ["class", "aria-selected", "hidden"]
                });
            }
            on(list, "click", schedule);
            on(list, "keydown", schedule);
            on(window, "resize", schedule);
            on(doc, "ar:preloaded", schedule);
            if (doc.fonts && doc.fonts.ready) doc.fonts.ready.then(schedule);
            schedule();
        });
    }

    /* ----------------------------------------------------------------------
       Add to cart — one item flies from the product to the cart target
       ---------------------------------------------------------------------- */
    function cartTarget() {
        var icon = $(".ar-cartbtn__icon");
        if (icon && icon.getBoundingClientRect().width > 0) return icon;
        var bottom = $('.ar-bottomnav [data-ar-open="ar-drawer-cart"]');
        if (bottom && bottom.getBoundingClientRect().width > 0) return bottom;
        var fallback = $("[data-ar-cart-toggle]");
        return fallback && fallback.getBoundingClientRect().width > 0 ? fallback : null;
    }

    function pulseCart(target) {
        if (!target) return;
        target.classList.remove("is-fly-target");
        void target.offsetWidth;
        target.classList.add("is-fly-target");
        setTimeout(function () { target.classList.remove("is-fly-target"); }, 640);
    }

    function flyToCart(img) {
        var target = cartTarget();
        if (!target) return;

        if (reduce.matches || !img || typeof img.animate !== "function") {
            pulseCart(target);
            return;
        }

        var ir = img.getBoundingClientRect();
        var tr = target.getBoundingClientRect();
        if (!ir.width || !ir.height || !tr.width || !tr.height) { pulseCart(target); return; }

        var size = Math.round(clamp(ir.width * 0.42, 54, 88));
        var startX = ir.left + ir.width / 2 - size / 2;
        var startY = ir.top + ir.height / 2 - size / 2;
        var endX = tr.left + tr.width / 2;
        var endY = tr.top + tr.height / 2;
        var dx = endX - (startX + size / 2);
        var dy = endY - (startY + size / 2);
        var lift = clamp(Math.abs(dy) * 0.35, 60, 150);

        var ghost = doc.createElement("div");
        ghost.className = "ar-fly";
        ghost.setAttribute("aria-hidden", "true");
        ghost.style.left = startX + "px";
        ghost.style.top = startY + "px";
        ghost.style.width = size + "px";
        ghost.style.height = size + "px";

        var clone = doc.createElement("img");
        clone.src = img.currentSrc || img.src;
        clone.alt = "";
        ghost.appendChild(clone);
        doc.body.appendChild(ghost);

        var anim = ghost.animate([
            { transform: "translate3d(0,0,0) scale(1) rotate(0deg)", opacity: 1 },
            { transform: "translate3d(" + (dx * 0.5).toFixed(1) + "px," + (dy * 0.25 - lift).toFixed(1) + "px,0) scale(.74) rotate(-7deg)", opacity: 1, offset: 0.55 },
            { transform: "translate3d(" + dx.toFixed(1) + "px," + dy.toFixed(1) + "px,0) scale(.16) rotate(5deg)", opacity: 0.15 }
        ], {
            duration: 680,
            easing: "cubic-bezier(.22,.61,.36,1)",
            fill: "forwards"
        });

        var finished = false;
        var finish = function () {
            if (finished) return;
            finished = true;
            if (ghost.parentNode) ghost.parentNode.removeChild(ghost);
            pulseCart(target);
        };
        if (anim.finished && anim.finished.then) anim.finished.then(finish).catch(finish);
        else anim.onfinish = finish;
        setTimeout(finish, 1000);
    }

    function initFlyToCart() {
        var last = null;

        on(doc, "submit", function (e) {
            var form = e.target && e.target.closest ? e.target.closest("[data-ar-cart-add]") : null;
            if (!form || form.dataset.arBusy === "1") return;

            var btn = $("[data-ar-add-btn]", form);
            var card = form.closest(".ar-product");
            var pdp = form.closest(".ar-pdp");
            var img = card ? $(".product-image", card)
                : (pdp ? $(".ar-gallery__slide img", pdp) : null);

            last = { btn: btn, img: img, at: Date.now() };
        }, true);

        on(doc, "ar:cart:updated", function (e) {
            if (!last || Date.now() - last.at > 4500) return;
            var item = last;
            last = null;
            var payload = e.detail || {};
            if (!payload.ok) return;
            flyToCart(item.img);
        });
    }

    /* ----------------------------------------------------------------------
       Product gallery — hover zoom that follows the pointer
       ---------------------------------------------------------------------- */
    function initGalleryZoom() {
        if (reduce.matches || !finePointer.matches) return;

        $$(".ar-gallery__main").forEach(function (main) {
            if (!main.querySelector(".ar-gallery__slide img")) return;

            var zoom = function (e) {
                if (e.target.closest("button, a")) {
                    main.classList.remove("is-zoomed");
                    return;
                }
                var r = main.getBoundingClientRect();
                if (!r.width || !r.height) return;
                var x = clamp(((e.clientX - r.left) / r.width) * 100, 8, 92);
                var y = clamp(((e.clientY - r.top) / r.height) * 100, 8, 92);
                main.style.setProperty("--zx", x.toFixed(1) + "%");
                main.style.setProperty("--zy", y.toFixed(1) + "%");
                main.classList.add("is-zoomed");
            };

            on(main, "pointerenter", zoom);
            on(main, "pointermove", zoom, { passive: true });
            on(main, "pointerleave", function () { main.classList.remove("is-zoomed"); });
        });
    }

    /* ----------------------------------------------------------------------
       Back-to-top reading ring
       ---------------------------------------------------------------------- */
    function initScrollRing() {
        var top = doc.getElementById("scroll-top");
        if (!top) return;
        var frame = 0;
        var max = 1;
        var lastVal = -1;

        var measure = function () { max = Math.max(1, root.scrollHeight - window.innerHeight); };
        var paint = function () {
            frame = 0;
            /* Only repaint the conic ring while the button is actually shown;
               never write custom properties on every frame for a hidden node. */
            var y = window.pageYOffset || root.scrollTop || 0;
            if (y <= 700 && lastVal === -1) return;
            var ratio = clamp(y / max, 0, 1);
            var pct = Math.round(ratio * 200) / 2; /* 0.5% granularity */
            if (pct === lastVal) return;
            lastVal = pct;
            top.style.setProperty("--ar-progress", String(pct));
        };
        var schedule = function () {
            if (frame) return;
            frame = requestAnimationFrame(paint);
        };

        measure();
        on(window, "scroll", schedule, { passive: true });
        on(window, "resize", function () { measure(); schedule(); }, { passive: true });
        on(window, "load", function () { measure(); schedule(); });
        paint();
    }

    /* ----------------------------------------------------------------------
       Shared-element transition: clicked card image -> product page hero
       ---------------------------------------------------------------------- */
    function clearHeroNames() {
        $$(".product-image").forEach(function (img) {
            if (img.style.viewTransitionName === "ar-product-hero") img.style.viewTransitionName = "";
        });
    }

    function initProductHeroTransition() {
        if (!("viewTransitionName" in doc.documentElement.style)) return;

        on(doc, "click", function (e) {
            if (e.defaultPrevented || e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
            var link = e.target.closest ? e.target.closest(".product-media > a, .product-title a") : null;
            if (!link) return;
            var card = link.closest(".ar-product");
            var img = card && $(".product-image", card);
            if (!img) return;
            clearHeroNames();
            img.style.viewTransitionName = "ar-product-hero";
        });

        on(window, "pageshow", clearHeroNames);
    }

    /* ----------------------------------------------------------------------
       Mobile bottom navigation — one shared pill glides between items
       ---------------------------------------------------------------------- */
    function initBottomNav() {
        var nav = $(".ar-bottomnav");
        var inner = nav && $(".ar-bottomnav__inner", nav);
        if (!inner) return;

        var items = $$(":scope > a, :scope > button", inner);
        if (!items.length) return;

        var ink = $(".ar-bnav__ink", inner);
        if (!ink) {
            ink = doc.createElement("span");
            ink.className = "ar-bnav__ink";
            ink.setAttribute("aria-hidden", "true");
            inner.insertBefore(ink, inner.firstChild);
        }

        var base = items.filter(function (el) { return el.classList.contains("is-active"); })[0] || items[0];
        var temp = null;
        var frame = 0;

        var paint = function (el, animate) {
            if (!el) return;
            var ir = inner.getBoundingClientRect();
            var icon = $("i", el) || el;
            var r = icon.getBoundingClientRect();
            if (!ir.width || !r.width) { ink.classList.remove("is-on"); return; }
            var w = ink.offsetWidth || 52;
            var h = ink.offsetHeight || 34;
            var x = r.left - ir.left + r.width / 2 - w / 2;
            var y = r.top - ir.top + r.height / 2 - h / 2;
            if (!animate) ink.classList.remove("is-ready");
            ink.style.setProperty("--bnav-x", x.toFixed(1) + "px");
            ink.style.setProperty("--bnav-y", y.toFixed(1) + "px");
            ink.classList.add("is-on");
            if (!animate) {
                void ink.offsetWidth;
                requestAnimationFrame(function () { ink.classList.add("is-ready"); });
            }
        };
        var schedule = function (el, animate) {
            if (frame) cancelAnimationFrame(frame);
            frame = requestAnimationFrame(function () { frame = 0; paint(el, animate); });
        };

        var setTemp = function (btn) {
            if (!btn) return;
            if (temp === btn) return;
            if (temp) temp.classList.remove("is-active");
            if (base && base !== btn) base.classList.remove("is-active");
            btn.classList.add("is-active");
            temp = btn;
            schedule(btn, true);
        };
        var clearTemp = function () {
            if (!temp) return;
            temp.classList.remove("is-active");
            temp = null;
            if (base) base.classList.add("is-active");
            schedule(base, true);
        };

        items.forEach(function (el) {
            on(el, "click", function () {
                if (el.tagName === "A") schedule(el, true);
            });
            on(el, "keydown", function (e) {
                if (e.key === "Enter" || e.key === " ") schedule(el, true);
            });
        });

        /* Search / cart buttons light up while their layer is open */
        [["ar-search", '[data-ar-open="ar-search"]'], ["ar-drawer-cart", '[data-ar-open="ar-drawer-cart"]']].forEach(function (pair) {
            var layer = doc.getElementById(pair[0]);
            var btn = $(pair[1], inner);
            if (!layer || !btn) return;
            on(layer, "ar:open", function () { setTemp(btn); });
            on(layer, "ar:close", function () { clearTemp(); });
        });

        on(window, "resize", function () { schedule(temp || base, false); });
        on(window, "orientationchange", function () { schedule(temp || base, false); });
        on(doc, "ar:preloaded", function () { schedule(temp || base, false); });
        if (doc.fonts && doc.fonts.ready) doc.fonts.ready.then(function () { schedule(temp || base, false); });
        if ("ResizeObserver" in window) {
            new ResizeObserver(function () { schedule(temp || base, false); }).observe(inner);
        }
        schedule(base, false);
    }

    /* ----------------------------------------------------------------------
       Swipe-to-dismiss for mobile drawers and bottom sheets
       ---------------------------------------------------------------------- */
    function initSheetGestures() {
        var mobile = window.matchMedia("(max-width: 768px)");
        var overlay = doc.getElementById("ar-overlay");

        $$(".ar-drawer").forEach(function (el) {
            var isSheet = el.id === "ar-drawer-cart" || el.id === "ar-filters";
            var start = null;
            var blockClick = false;
            var blockTimer = 0;

            on(doc, "click", function (e) {
                if (!blockClick) return;
                e.preventDefault();
                e.stopPropagation();
                blockClick = false;
            }, true);

            var clearInline = function () {
                el.classList.remove("is-dragging");
                el.style.transition = "";
                el.style.transform = "";
                if (overlay) {
                    overlay.style.transition = "";
                    overlay.style.opacity = "";
                }
                root.classList.remove("ar-dragging");
            };

            on(el, "ar:close", function () {
                start = null;
                clearInline();
            });

            on(el, "pointerdown", function (e) {
                if (!mobile.matches || !el.classList.contains("is-open")) return;
                if (e.pointerType === "mouse" && e.button !== 0) return;
                if (start) return;
                if (e.target.closest("input, textarea, select, [data-ar-no-swipe]")) return;
                var head = e.target.closest(".ar-drawer__head");
                var body = e.target.closest(".ar-drawer__body");
                if (!head && !body) return;
                if (isSheet) {
                    /* Sheets drag by their grab handle / header only; the
                       scrolling body keeps native vertical scrolling. */
                    if (!head || e.target.closest("button, a")) return;
                }
                start = {
                    id: e.pointerId,
                    x: e.clientX,
                    y: e.clientY,
                    t: performance.now(),
                    axis: null,
                    dist: 0,
                    dragging: false,
                    dir: 1,
                    width: el.getBoundingClientRect().width,
                    height: el.getBoundingClientRect().height
                };
            });

            on(el, "pointermove", function (e) {
                if (!start || e.pointerId !== start.id) return;
                var dx = e.clientX - start.x;
                var dy = e.clientY - start.y;

                if (!start.dragging) {
                    if (isSheet) {
                        if (dy > 7 && dy > Math.abs(dx) * 1.1) {
                            start.axis = "y";
                        } else if (Math.abs(dx) > 10 || dy < -10) {
                            start = null;
                            return;
                        } else {
                            return;
                        }
                    } else {
                        var dir = window.getComputedStyle(el).direction === "rtl" ? 1 : -1;
                        var closeDx = dx * dir;
                        if (closeDx > 7 && Math.abs(dx) > Math.abs(dy) * 1.1) {
                            start.axis = "x";
                            start.dir = dir;
                        } else if (Math.abs(dy) > 10 && Math.abs(dy) > Math.abs(dx)) {
                            start = null;
                            return;
                        } else {
                            return;
                        }
                    }
                    start.dragging = true;
                    el.classList.add("is-dragging");
                    root.classList.add("ar-dragging");
                    if (overlay) overlay.style.transition = "none";
                    try { el.setPointerCapture(e.pointerId); } catch (err) {}
                }

                if (e.cancelable) e.preventDefault();

                var size = isSheet ? start.height : start.width;
                var dist;
                if (isSheet) {
                    dist = dy < 0 ? dy * 0.22 : dy;
                    el.style.transform = "translate3d(0," + dist.toFixed(1) + "px,0)";
                } else {
                    var raw = dx * start.dir;
                    dist = raw < 0 ? raw * 0.22 : raw;
                    el.style.transform = "translate3d(" + (dist * start.dir).toFixed(1) + "px,0,0)";
                }
                start.dist = dist;
                if (overlay) {
                    var progress = clamp(dist / Math.max(size, 1), 0, 1);
                    overlay.style.opacity = String(1 - progress * 0.85);
                }
            });

            var finish = function (e) {
                if (!start || (e && e.pointerId !== start.id)) return;
                var s = start;
                start = null;
                if (!s.dragging) return;

                var elapsed = Math.max(1, performance.now() - s.t);
                var velocity = s.dist / elapsed;
                var size = isSheet ? s.height : s.width;
                var shouldClose = s.dist > Math.min(140, size * 0.28) || (velocity > 0.45 && s.dist > 24);

                blockClick = true;
                clearTimeout(blockTimer);
                blockTimer = setTimeout(function () { blockClick = false; }, 80);

                if (shouldClose && window.Ario && window.Ario.closeLayer) {
                    el.classList.remove("is-dragging");
                    el.style.transform = "";
                    if (overlay) {
                        overlay.style.transition = "";
                        overlay.style.opacity = "";
                    }
                    root.classList.remove("ar-dragging");
                    window.Ario.closeLayer(el);
                    clearInline();
                } else {
                    clearInline();
                }
            };
            on(el, "pointerup", finish);
            on(el, "pointercancel", function (e) {
                if (!start || e.pointerId !== start.id) return;
                var s = start;
                start = null;
                if (s.dragging) clearInline();
            });
        });
    }

    /* ----------------------------------------------------------------------
       Home hero slider — accessible crossfade with pause on hover/focus
       ---------------------------------------------------------------------- */
    function initHeroSlider() {
        var rootEl = $("[data-ar-hero-slider]");
        if (!rootEl) return;

        var slides = $$("[data-ar-hero-slide]", rootEl);
        var dots = $$("[data-ar-hero-dot]", rootEl);
        if (slides.length < 2) return;

        var index = Math.max(0, slides.findIndex(function (s) { return s.classList.contains("is-active"); }));
        var timer = 0;
        var hovering = false;
        var focusInside = false;
        var userPaused = false;
        var manualStopped = false;

        /* Explicit pause / play control (WCAG 2.2.2 & Apple Motion guidance).
           Created in JS only: without JS autoplay never runs, so none is needed. */
        var playBtn = null;
        var ui = $(".ar-hero-ui", rootEl);
        if (ui) {
            playBtn = doc.createElement("button");
            playBtn.type = "button";
            playBtn.className = "ar-hero-play";
            playBtn.setAttribute("data-ar-hero-playtoggle", "");
            playBtn.setAttribute("aria-pressed", "false");
            playBtn.setAttribute("aria-label", "توقف پخش خودکار اسلایدها");
            playBtn.innerHTML = '<svg viewBox="0 0 12 12" aria-hidden="true" focusable="false">' +
                '<path class="ar-pause-bars" d="M3 1.6h2.1v8.8H3zM6.9 1.6H9v8.8H6.9z"/>' +
                '<path class="ar-pause-play" d="M3.2 1.5L10 6l-6.8 4.5z"/></svg>';
            ui.insertBefore(playBtn, ui.firstChild);
        }

        var syncPlayBtn = function () {
            if (!playBtn) return;
            var paused = userPaused || manualStopped || reduce.matches;
            playBtn.setAttribute("aria-pressed", paused ? "true" : "false");
            var label = paused ? "پخش خودکار اسلایدها" : "توقف پخش خودکار اسلایدها";
            playBtn.setAttribute("aria-label", label);
            playBtn.setAttribute("title", label);
        };

        var paint = function (next) {
            index = (next + slides.length) % slides.length;
            slides.forEach(function (slide, i) {
                var active = i === index;
                slide.classList.toggle("is-active", active);
                slide.setAttribute("aria-hidden", active ? "false" : "true");
                if ("inert" in slide) slide.inert = !active;
            });
            dots.forEach(function (dot, i) {
                var active = i === index;
                dot.classList.toggle("is-active", active);
                dot.setAttribute("aria-current", active ? "true" : "false");
            });
        };

        var stop = function () {
            if (timer) { clearInterval(timer); timer = 0; }
        };

        var start = function () {
            stop();
            if (reduce.matches || hovering || userPaused || manualStopped || doc.hidden) return;
            if (focusInside && doc.activeElement !== playBtn) return;
            timer = setInterval(function () { paint(index + 1); }, 6800);
        };

        var goManual = function (next) {
            manualStopped = true;
            syncPlayBtn();
            paint(next);
            stop();
        };

        dots.forEach(function (dot, i) {
            on(dot, "click", function () { goManual(i); });
        });
        var prev = $("[data-ar-hero-prev]", rootEl);
        var next = $("[data-ar-hero-next]", rootEl);
        on(prev, "click", function () { goManual(index - 1); });
        on(next, "click", function () { goManual(index + 1); });

        if (playBtn) {
            on(playBtn, "click", function () {
                var isPaused = userPaused || manualStopped;
                userPaused = !isPaused;
                manualStopped = false;
                syncPlayBtn();
                if (isPaused) start();
                else stop();
            });
        }

        on(rootEl, "keydown", function (e) {
            if (e.key === "ArrowLeft") { e.preventDefault(); goManual(index + 1); }
            if (e.key === "ArrowRight") { e.preventDefault(); goManual(index - 1); }
        });

        /* touch swipe (RTL: swipe to the left reveals the next slide) */
        var touchX = 0, touchY = 0, touchT = 0;
        on(rootEl, "touchstart", function (e) {
            if (!e.touches || e.touches.length !== 1) return;
            touchX = e.touches[0].clientX;
            touchY = e.touches[0].clientY;
            touchT = Date.now();
        }, { passive: true });
        on(rootEl, "touchend", function (e) {
            if (!e.changedTouches || !e.changedTouches.length) return;
            var dx = e.changedTouches[0].clientX - touchX;
            var dy = e.changedTouches[0].clientY - touchY;
            if (Math.abs(dx) < 42 || Math.abs(dx) < Math.abs(dy) * 1.3) return;
            if (Date.now() - touchT > 700) return;
            goManual(dx < 0 ? index + 1 : index - 1);
        }, { passive: true });
        on(rootEl, "mouseenter", function () { hovering = true; stop(); });
        on(rootEl, "mouseleave", function () { hovering = false; start(); });
        on(rootEl, "focusin", function () { focusInside = true; if (doc.activeElement !== playBtn) stop(); });
        on(rootEl, "focusout", function (e) {
            if (!rootEl.contains(e.relatedTarget)) { focusInside = false; start(); }
        });
        on(doc, "visibilitychange", start);
        if (reduce.addEventListener) reduce.addEventListener("change", function () { syncPlayBtn(); start(); });

        paint(index);
        syncPlayBtn();
        start();
    }

    /* ----------------------------------------------------------------------
       Boot
       ---------------------------------------------------------------------- */
    var boot = function () {
        initHeroSlider();
        initMarqueeToggle();
        initNavInk();
        initTabInk();
        initDrawerIndex();
        initBottomNav();
        initSheetGestures();
        initFlyToCart();
        initGalleryZoom();
        initScrollRing();
        initProductHeroTransition();
        whenUnlocked(initHeroParallax);
        initCountUp();
    };

    if (doc.readyState === "loading") on(doc, "DOMContentLoaded", boot);
    else boot();

    window.ArioMotion = { version: "2026-12-26f" };
})();
