/* Resource helper box. Needs SeniorUI from site.js  */
(function () {
	"use strict";
	var KEY = "resourceHelperOff";
	var FIRST_POST_BODY = ".post-body"; // the first post's body element
	var cache = {}, pending = {};

	function threadId() {
		var m = window.location.pathname.match(/\/t\/[^\/]+\/(\d+)/); // CONFIRM thread URL shape
		return m ? m[1] : null;
	}
	function h(tag, cls, text) {
		var e = document.createElement(tag);
		if (cls) e.className = cls;
		if (text) e.textContent = text; // textContent only: data is never parsed as HTML
		return e;
	}
	function isOff() { try { return localStorage.getItem(KEY) === "1"; } catch (e) { return false; } }
	function setOff(on) { try { on ? localStorage.setItem(KEY, "1") : localStorage.removeItem(KEY); } catch (e) { } }
	function btn(cls, label, attrs) {
		var b = h("button", cls, label);
		b.type = "button";
		Object.keys(attrs || {}).forEach(function (k) { b.setAttribute(k, attrs[k]); });
		return b;
	}

	function item(s) {
		var li = h("li", "rh-item");
		li.appendChild(h("h4", "rh-name", s.name));
		li.appendChild(h("p", "", s.description));
		var p = h("p");
		p.appendChild(h("strong", "", "Address: "));
		p.appendChild(document.createTextNode(s.address || ""));
		p.appendChild(document.createElement("br"));
		p.appendChild(h("strong", "", "Phone: "));
		var a = h("a", "rh-tel", s.phone || "");
		if (/^\+?\d+$/.test(s.phone_digits || "")) a.href = "tel:" + s.phone_digits; // blocks javascript: URLs
		p.appendChild(a);
		li.appendChild(p);
		var v = h("p");
		if (s.verified) {
			v.appendChild(h("span", "rh-badge", "Verified"));
			v.appendChild(document.createTextNode(" Last updated " + (s.updated || "")));
		} else {
			v.appendChild(h("span", "rh-unverified", s.updated ? "Last checked " + s.updated + " (may be out of date)" : "Not yet verified"));
		}
		li.appendChild(v);
		return li;
	}

	function build(data, id) {
		var box = h("section", "resource-helper");
		var tid = "rh-title-" + id;
		box.setAttribute("aria-labelledby", tid);
		var body = h("div", "rh-body");
		var title = h("h3", "rh-title");
		title.id = tid;
		title.tabIndex = -1;
		var icon = h("span", "", "\uD83E\uDD16 ");
		icon.setAttribute("aria-hidden", "true");
		title.appendChild(icon);
		title.appendChild(document.createTextNode("Suggested Local Resources "));
		title.appendChild(h("span", "rh-tag", "(Automated)"));
		body.appendChild(title);
		if (data.is_sample) body.appendChild(h("p", "rh-sample", "Sample data: these are not real listings."));
		body.appendChild(h("p", "rh-note",
			"Suggested automatically from our provider list. This is not advice or a recommendation. Please confirm details by phone."));
		var ul = h("ul", "rh-list");
		data.suggestions.forEach(function (s) { ul.appendChild(item(s)); });
		body.appendChild(ul);

		var actions = h("div", "rh-actions");
		var q = h("span", "rh-q", "Was this helpful?");
		q.id = "rh-q-" + id;
		actions.appendChild(q);
		var yes = btn("rh-btn", "Yes", { "aria-pressed": "false", "aria-describedby": q.id, "data-vote": "yes" });
		var no = btn("rh-btn", "No", { "aria-pressed": "false", "aria-describedby": q.id, "data-vote": "no" });
		var thanks = h("span", "rh-thanks");
		thanks.setAttribute("role", "status");
		actions.appendChild(yes); actions.appendChild(no); actions.appendChild(thanks);
		var hide = btn("rh-link", "Hide this suggestion", { "data-action": "hide" });
		var off = btn("rh-link", "Turn off Resource Helper", { "data-action": "off" });
		actions.appendChild(hide); actions.appendChild(off);
		body.appendChild(actions);

		var msg = h("p", "rh-hidden-msg", "Suggestions are hidden. ");
		var again = btn("rh-link", "Show again", { "data-action": "show" });
		msg.appendChild(again);
		box.appendChild(body); box.appendChild(msg);

		function show(hidden, focus) {
			body.hidden = hidden; msg.hidden = !hidden;
			if (focus) (hidden ? again : title).focus();
		}
		show(isOff(), false);
		box.addEventListener("click", function (ev) {
			var t = ev.target.closest("button"); if (!t) return;
			var act = t.getAttribute("data-action"), vote = t.getAttribute("data-vote");
			if (act === "hide") show(true, true);
			else if (act === "off") { setOff(true); show(true, true); }
			else if (act === "show") { setOff(false); show(false, true); }
			else if (vote) {
				[yes, no].forEach(function (b) { b.setAttribute("aria-pressed", String(b === t)); });
				thanks.textContent = "Thank you for your feedback."; // TODO: votes are not saved yet
			}
		});
		return box;
	}

	function place(body, data, id) {
		if (body.parentNode.querySelector(".resource-helper")) return;
		body.insertAdjacentElement("afterend", build(data, id));
	}

	function mount(body) {
		if (body !== document.querySelector(FIRST_POST_BODY)) return; // first post only
		var id = threadId(); if (!id) return;
		if (cache[id]) return place(body, cache[id], id);
		if (pending[id]) return;
		pending[id] = true;
		fetch("/senior/api/threads/" + id + "/resources/", {
			credentials: "same-origin", headers: { Accept: "application/json" }
		})
			.then(function (r) { return r.ok ? r.json() : null; })
			.then(function (data) {
				pending[id] = false;
				if (!data || !data.suggestions || !data.suggestions.length) return;
				cache[id] = data;
				var current = document.querySelector(FIRST_POST_BODY);
				if (current) place(current, data, id);
			})
			.catch(function () { pending[id] = false; });
	}

	if (window.SeniorUI && window.SeniorUI.onElement) {
		window.SeniorUI.onElement(FIRST_POST_BODY, mount);
	}
})();
