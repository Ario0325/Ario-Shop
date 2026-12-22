/* ==========================================================================
   Ario Shop — admin shell behaviour
   Drawer · popovers · theme · command palette · responsive tables.
   Progressive enhancement: every admin page works without this file.
   ========================================================================== */
(function () {
    'use strict';

    var doc = document;
    var body = doc.body;
    var root = doc.documentElement;
    root.classList.add('adm-js');
    var MOBILE = '(max-width: 1024px)';
    var THEME_KEY = 'ario-admin-theme';

    function faDigits(n) {
        return String(n).replace(/[0-9]/g, function (d) { return '۰۱۲۳۴۵۶۷۸۹'[Number(d)]; });
    }

    function $(sel, ctx) { return (ctx || doc).querySelector(sel); }
    function $$(sel, ctx) { return Array.prototype.slice.call((ctx || doc).querySelectorAll(sel)); }
    function isMobile() { return window.matchMedia(MOBILE).matches; }

    /* ── theme ─────────────────────────────────────────────────────────────── */
    var THEME_LIGHT = '#F3E7DC';
    var THEME_DARK = '#140913';

    function currentTheme() {
        return root.getAttribute('data-theme') === 'dark' ? 'dark' : 'light';
    }

    function applyTheme(theme) {
        if (theme === 'dark') root.setAttribute('data-theme', 'dark');
        else root.removeAttribute('data-theme');

        try { localStorage.setItem(THEME_KEY, theme); } catch (e) { /* private mode */ }

        var meta = $('meta[name="theme-color"]');
        if (meta) meta.setAttribute('content', theme === 'dark' ? THEME_DARK : THEME_LIGHT);

        var btn = $('#adm-theme');
        if (btn) btn.setAttribute('aria-label', theme === 'dark' ? 'روشن کردن پوسته' : 'تاریک کردن پوسته');

        doc.dispatchEvent(new CustomEvent('adm:themechange', { detail: { theme: theme } }));
    }

    /* circular reveal from the toggle button (View Transitions) */
    function switchTheme(next, trigger) {
        var reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
        if (!doc.startViewTransition || reduce) {
            applyTheme(next);
            return;
        }
        var rect = trigger && trigger.getBoundingClientRect
            ? trigger.getBoundingClientRect()
            : { left: window.innerWidth, top: 0, width: 0, height: 0 };
        var x = rect.left + rect.width / 2;
        var y = rect.top + rect.height / 2;
        var radius = Math.hypot(Math.max(x, window.innerWidth - x), Math.max(y, window.innerHeight - y));

        root.classList.add('adm-theme-vt');
        var vt = doc.startViewTransition(function () { applyTheme(next); });
        vt.ready.then(function () {
            root.animate(
                { clipPath: ['circle(0px at ' + x + 'px ' + y + 'px)', 'circle(' + radius + 'px at ' + x + 'px ' + y + 'px)'] },
                { duration: 460, easing: 'cubic-bezier(.16, 1, .3, 1)', fill: 'both', pseudoElement: '::view-transition-new(root)' }
            );
        }).catch(function () { /* transition skipped */ });
        var clear = function () { root.classList.remove('adm-theme-vt'); };
        vt.finished.then(clear).catch(clear);
    }

    function initTheme() {
        var btn = $('#adm-theme');
        var stored = null;
        try { stored = localStorage.getItem(THEME_KEY); } catch (e) { /* ignore */ }

        var theme = stored === 'dark' || (!stored && window.matchMedia('(prefers-color-scheme: dark)').matches)
            ? 'dark'
            : 'light';
        if (theme === 'dark') root.setAttribute('data-theme', 'dark');
        var meta = $('meta[name="theme-color"]');
        if (meta) meta.setAttribute('content', theme === 'dark' ? THEME_DARK : THEME_LIGHT);
        if (btn) {
            btn.setAttribute('aria-label', theme === 'dark' ? 'روشن کردن پوسته' : 'تاریک کردن پوسته');
            btn.addEventListener('click', function () {
                switchTheme(currentTheme() === 'dark' ? 'light' : 'dark', btn);
            });
        }
    }

    /* ── nav drawer (mobile) ───────────────────────────────────────────────── */
    function initDrawer() {
        var rail = $('#adm-rail');
        var burger = $('#adm-burger');
        var scrim = $('#adm-scrim');
        var close = $('#adm-rail-close');
        if (!rail || !burger || !scrim) return;

        function open() {
            body.classList.add('adm-nav-open');
            scrim.hidden = false;
            requestAnimationFrame(function () { scrim.style.display = ''; });
            burger.setAttribute('aria-expanded', 'true');
        }
        function shut() {
            body.classList.remove('adm-nav-open');
            scrim.hidden = true;
            burger.setAttribute('aria-expanded', 'false');
        }

        burger.addEventListener('click', function () {
            if (body.classList.contains('adm-nav-open')) { shut(); burger.focus(); }
            else open();
        });
        scrim.addEventListener('click', function () { shut(); burger.focus(); });
        if (close) close.addEventListener('click', function () { shut(); burger.focus(); });

        doc.addEventListener('keydown', function (e) {
            if (e.key === 'Escape' && body.classList.contains('adm-nav-open')) shut();
        });

        var mq = window.matchMedia(MOBILE);
        var onWidth = function () { if (!mq.matches) shut(); };
        if (mq.addEventListener) mq.addEventListener('change', onWidth);
        else if (mq.addListener) mq.addListener(onWidth);
    }

    /* ── popovers ──────────────────────────────────────────────────────────── */
    function initPopovers() {
        var pops = $$('[data-pop]');
        if (!pops.length) return;

        function closeAll(except) {
            pops.forEach(function (pop) {
                if (pop === except) return;
                var panel = $('[data-pop-toggle]', pop);
                var id = panel && panel.getAttribute('aria-controls');
                var target = id ? doc.getElementById(id) : null;
                if (target) target.hidden = true;
                if (panel) panel.setAttribute('aria-expanded', 'false');
            });
        }

        pops.forEach(function (pop) {
            var toggle = $('[data-pop-toggle]', pop);
            if (!toggle) return;
            var id = toggle.getAttribute('aria-controls');
            var panel = id ? doc.getElementById(id) : null;
            if (!panel) return;

            toggle.addEventListener('click', function (e) {
                e.stopPropagation();
                var willOpen = panel.hidden;
                closeAll(pop);
                panel.hidden = !willOpen;
                toggle.setAttribute('aria-expanded', willOpen ? 'true' : 'false');
                if (willOpen) {
                    var focusable = panel.querySelector('a, button, input');
                    if (focusable && e.detail !== 0) focusable.focus({ preventScroll: true });
                }
            });
        });

        doc.addEventListener('click', function (e) {
            var inside = pops.some(function (pop) { return pop.contains(e.target); });
            if (!inside) closeAll(null);
        });

        doc.addEventListener('keydown', function (e) {
            if (e.key !== 'Escape') return;
            var opened = pops.filter(function (pop) {
                return $('[data-pop-toggle]', pop) && $('[data-pop-toggle]', pop).getAttribute('aria-expanded') === 'true';
            });
            if (opened.length) {
                closeAll(null);
                var toggle = $('[data-pop-toggle]', opened[0]);
                if (toggle) toggle.focus();
            }
        });
    }

    /* ── command palette ───────────────────────────────────────────────────── */
    function initPalette() {
        var palette = $('#adm-palette');
        if (!palette) return;

        var input = $('#adm-palette-input');
        var list = $('#adm-palette-list');
        var empty = $('#adm-palette-empty');
        var items = $$('[data-palette-item]', list);
        var selected = -1;

        var trMap = { 'ي': 'ی', 'ك': 'ک', 'ۀ': 'ه', 'أ': 'ا', 'إ': 'ا', 'آ': 'ا', 'ؤ': 'و', 'ة': 'ه' };
        function normalize(text) {
            return String(text || '')
                .toLowerCase()
                .replace(/[\u064B-\u065F\u0670\u0640\u200c\u200d]/g, '')
                .replace(/[يكۀأإآؤة]/g, function (ch) { return trMap[ch] || ch; })
                .replace(/[۰-۹]/g, function (d) { return String(d.charCodeAt(0) - 0x06F0); })
                .replace(/[٠-٩]/g, function (d) { return String(d.charCodeAt(0) - 0x0660); })
                .replace(/\s+/g, ' ')
                .trim();
        }

        items.forEach(function (item) {
            item._search = normalize(item.getAttribute('data-search') + ' ' + item.textContent);
        });

        function visibleItems() {
            return items.filter(function (item) { return !item.hidden; });
        }

        function select(index) {
            var shown = visibleItems();
            items.forEach(function (item) {
                item.classList.remove('is-selected');
                item.setAttribute('aria-selected', 'false');
            });
            if (!shown.length) { selected = -1; return; }
            if (index < 0) index = shown.length - 1;
            if (index >= shown.length) index = 0;
            selected = index;
            shown.forEach(function (item, i) {
                var on = i === selected;
                item.classList.toggle('is-selected', on);
                item.setAttribute('aria-selected', on ? 'true' : 'false');
                if (on && item.scrollIntoView) item.scrollIntoView({ block: 'nearest' });
            });
        }

        function filter() {
            var q = normalize(input.value);
            var shown = 0;
            items.forEach(function (item) {
                var match = !q || item._search.indexOf(q) !== -1;
                item.hidden = !match;
                if (match) shown += 1;
            });
            if (empty) empty.hidden = shown !== 0;
            selected = -1;
            if (shown) select(0);
        }

        function open() {
            palette.hidden = false;
            body.classList.add('adm-palette-open');
            input.value = '';
            filter();
            input.focus();
        }

        function shut() {
            palette.hidden = true;
            body.classList.remove('adm-palette-open');
        }

        ['#adm-search-open', '#adm-search-open-rail'].forEach(function (sel) {
            var btn = $(sel);
            if (btn) btn.addEventListener('click', open);
        });

        $$('[data-palette-close]', palette).forEach(function (el) {
            el.addEventListener('click', shut);
        });

        input.addEventListener('input', filter);

        input.addEventListener('keydown', function (e) {
            if (e.key === 'ArrowDown') { e.preventDefault(); select(selected + 1); }
            else if (e.key === 'ArrowUp') { e.preventDefault(); select(selected - 1); }
            else if (e.key === 'Enter') {
                var shown = visibleItems();
                if (selected >= 0 && shown[selected]) {
                    e.preventDefault();
                    window.location.href = shown[selected].getAttribute('href');
                }
            } else if (e.key === 'Escape') { shut(); }
        });

        doc.addEventListener('keydown', function (e) {
            if ((e.ctrlKey || e.metaKey) && (e.key === 'k' || e.key === 'K')) {
                e.preventDefault();
                if (palette.hidden) open(); else shut();
            } else if (e.key === 'Escape' && !palette.hidden) {
                shut();
            }
        });
    }

    /* ── mobile table labels ───────────────────────────────────────────────── */
    function initTableLabels() {
        $$('table#result_list, table.tabular-data, .inline-group .tabular table').forEach(function (table) {
            var headers = $$('thead th', table).map(function (th) {
                return (th.textContent || '').trim();
            });
            if (!headers.length) return;
            $$('tbody tr', table).forEach(function (row) {
                var cells = row.children;
                for (var i = 0; i < cells.length; i += 1) {
                    var cell = cells[i];
                    if (cell.tagName === 'TD' || cell.tagName === 'TH') {
                        var label = headers[i] || '';
                        if (label && !cell.hasAttribute('data-label')) {
                            cell.setAttribute('data-label', label);
                        }
                    }
                }
            });
        });
    }

    /* ── sticky topbar shadow ──────────────────────────────────────────────── */
    function initScrollState() {
        var topbar = $('.adm-topbar');
        if (!topbar) return;
        var update = function () { topbar.classList.toggle('is-scrolled', window.scrollY > 6); };
        update();
        window.addEventListener('scroll', update, { passive: true });
    }

    /* ── bulk-action feedback ──────────────────────────────────────────────── */
    function initActionFeedback() {
        var form = $('#changelist-form');
        if (!form) return;
        form.addEventListener('submit', function () {
            var checked = form.querySelectorAll('input.action-select:checked').length;
            var button = form.querySelector('button[name="index"]');
            if (button && checked > 0) button.disabled = true;
        });
    }

    /* ── keep selected nav item in view ────────────────────────────────────── */
    function initActiveNav() {
        var active = $('.adm-navlink.is-active');
        if (active && active.scrollIntoView) active.scrollIntoView({ block: 'nearest' });
    }

    /* ── compact mobile filters: toggle pill + bottom sheet ────────────────── */
    function initFilterCollapse() {
        var filter = $('#changelist-filter');
        if (!filter) return;
        var mq = window.matchMedia('(max-width: 1024px)');
        if (!mq.matches) return;
        $$('details', filter).forEach(function (item) { item.open = false; });

        var host = filter.parentNode;
        var list = $('#changelist') || host;
        if (!host) return;

        var toggle = doc.createElement('button');
        toggle.type = 'button';
        toggle.className = 'adm-filter-toggle';
        toggle.setAttribute('aria-controls', 'changelist-filter');
        toggle.setAttribute('aria-expanded', 'false');
        var activeCount = filter.querySelectorAll('details li.selected').length;
        toggle.innerHTML = '<svg aria-hidden="true"><use href="#i-layers"/></svg><span>فیلترها</span>' +
            (activeCount ? '<span class="adm-filter-toggle__badge">' + faDigits(activeCount) + '</span>' : '');
        host.insertBefore(toggle, filter);

        var close = doc.createElement('button');
        close.type = 'button';
        close.className = 'adm-filter-close';
        close.setAttribute('aria-label', 'بستن فیلترها');
        close.innerHTML = '<svg aria-hidden="true"><use href="#i-close"/></svg><span>بستن</span>';
        filter.insertBefore(close, filter.firstChild);

        var scrim = doc.createElement('div');
        scrim.className = 'adm-filter-scrim';
        doc.body.appendChild(scrim);

        function setOpen(open) {
            list.classList.toggle('is-filters-open', open);
            body.classList.toggle('adm-filters-open', open);
            toggle.setAttribute('aria-expanded', open ? 'true' : 'false');
            if (open) close.focus(); else toggle.focus();
        }
        toggle.addEventListener('click', function () { setOpen(!list.classList.contains('is-filters-open')); });
        close.addEventListener('click', function () { setOpen(false); });
        scrim.addEventListener('click', function () { setOpen(false); });
        doc.addEventListener('keydown', function (e) {
            if (e.key === 'Escape' && list.classList.contains('is-filters-open')) setOpen(false);
        });
    }

    /* ── mobile bottom nav: sliding ink pill ───────────────────────────────── */
    function initBottomNav() {
        var nav = $('#adm-bnav');
        if (!nav) return;
        var items = $$('.adm-bnav__item', nav);
        var active = $('.adm-bnav__item.is-active', nav);
        if (active && items.length) {
            var index = items.indexOf(active);
            nav.style.setProperty('--adm-bnav-i', String(Math.max(index, 0)));
            nav.classList.add('is-ready');
        }
        var menu = $('#adm-bnav-menu');
        if (menu) {
            menu.addEventListener('click', function () {
                var burger = $('#adm-burger');
                if (burger) burger.click();
            });
        }
    }

    /* ── flag pages with a save bar (hides bottom nav even without :has) ───── */
    function initSubmitFlag() {
        if ($('.submit-row')) body.classList.add('adm-has-submit');
    }

    /* ── live preview chip for image uploads ───────────────────────────────── */
    var IMAGE_EXT = /\.(jpe?g|png|webp|gif|bmp|tiff?|heic|heif|avif)$/i;

    function humanSize(bytes) {
        if (!bytes && bytes !== 0) return '';
        if (bytes >= 1024 * 1024) return (bytes / (1024 * 1024)).toFixed(1).replace('.', '٫') + ' مگابایت';
        return Math.max(Math.round(bytes / 1024), 1).toLocaleString('fa-IR') + ' کیلوبایت';
    }

    function initFilePreviews() {
        var inputs = $$('input[type="file"]');
        if (!inputs.length || !window.FileReader || !window.URL || !URL.createObjectURL) return;

        inputs.forEach(function (input) {
            if (input.dataset.admPreview === '1') return;
            input.dataset.admPreview = '1';
            var holder = null;
            var objectUrl = null;

            function clear() {
                if (objectUrl) { try { URL.revokeObjectURL(objectUrl); } catch (e) { /* ignore */ } objectUrl = null; }
                if (holder && holder.parentNode) holder.parentNode.removeChild(holder);
                holder = null;
            }

            input.addEventListener('change', function () {
                clear();
                var file = input.files && input.files[0];
                if (!file) return;
                var accept = (input.getAttribute('accept') || '').toLowerCase();
                var looksImage = (accept.indexOf('image') !== -1) || IMAGE_EXT.test(file.name || '');
                if (!looksImage || (file.type && file.type.indexOf('image/') !== 0 && !IMAGE_EXT.test(file.name || ''))) return;

                holder = doc.createElement('div');
                holder.className = 'adm-filepreview';
                var thumb = doc.createElement('span');
                thumb.className = 'adm-filepreview__thumb';
                var img = doc.createElement('img');
                img.alt = '';
                try {
                    objectUrl = URL.createObjectURL(file);
                    img.src = objectUrl;
                } catch (e) { /* ignore */ }
                thumb.appendChild(img);

                var meta = doc.createElement('span');
                meta.className = 'adm-filepreview__meta';
                var name = doc.createElement('strong');
                name.textContent = file.name;
                var info = doc.createElement('small');
                info.textContent = 'حجم اصلی: ' + humanSize(file.size) + ' · هنگام ذخیره خودکار فشرده می‌شود';
                meta.appendChild(name);
                meta.appendChild(info);

                var badge = doc.createElement('span');
                badge.className = 'adm-filepreview__badge';
                badge.textContent = 'بهینه‌سازی خودکار';

                holder.appendChild(thumb);
                holder.appendChild(meta);
                holder.appendChild(badge);

                var anchor = input.closest ? input.closest('.flex-container') || input : input;
                if (anchor.parentNode) anchor.parentNode.insertBefore(holder, anchor.nextSibling);
            });
        });
    }

    /* ── pointer-tracked sheen on glass cards (fine pointers only) ─────────── */
    function initSheen() {
        if (!window.matchMedia('(hover: hover) and (pointer: fine)').matches) return;
        if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
        var selector = '.panel, fieldset.module, .inline-related, .module-card, .login-card, .adm-stats, #changelist-filter details, .kpi';
        var frame = 0;
        var lastEvent = null;

        doc.addEventListener('pointermove', function (event) {
            lastEvent = event;
            if (frame) return;
            frame = window.requestAnimationFrame(function () {
                frame = 0;
                var ev = lastEvent;
                if (!ev) return;
                var card = ev.target && ev.target.closest ? ev.target.closest(selector) : null;
                if (!card) return;
                var rect = card.getBoundingClientRect();
                card.style.setProperty('--adm-mx', Math.round(ev.clientX - rect.left) + 'px');
                card.style.setProperty('--adm-my', Math.round(ev.clientY - rect.top) + 'px');
            });
        }, { passive: true });
    }

    function boot() {
        initTheme();
        initDrawer();
        initPopovers();
        initPalette();
        initTableLabels();
        initFilterCollapse();
        initScrollState();
        initActionFeedback();
        initActiveNav();
        initBottomNav();
        initSubmitFlag();
        initFilePreviews();
        initSheen();
        doc.addEventListener('formset:added', function () { initTableLabels(); initFilePreviews(); });
    }

    if (doc.readyState === 'loading') doc.addEventListener('DOMContentLoaded', boot);
    else boot();
})();
