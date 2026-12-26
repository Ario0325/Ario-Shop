/**
 * Ario Shop - Cloudflare Worker Proxy
 *
 * PythonAnywhere free plan blocks outbound HTTP to n8n.cloud.
 * Django sends server-to-server POST requests here, this worker forwards them
 * to the fixed allowlist of n8n webhook paths.
 *
 * Routes:
 *   POST /webhook/new-order-notify   -> n8n /webhook/new-order-notify
 *   POST /webhook/django-auth-event  -> n8n /webhook/django-auth-event
 *   POST /webhook/order-paid         -> n8n /webhook/order-paid
 *   GET  /                          -> health check
 *
 * Hardening notes:
 * - No CORS headers (server-to-server proxy is never called from a browser).
 * - redirect: "manual" so a 307/308 redirect cannot forward X-Webhook-Secret
 *   to an unexpected host.
 * - Only Content-Type and X-Webhook-Secret are forwarded upstream; cookies,
 *   Authorization headers and client IP/CF headers never leave the edge.
 * - Upstream Set-Cookie and internal upstream URLs are never returned to callers.
 * - Bounded request body size to prevent abuse as an open payload relay.
 */

const N8N_BASE_URL = "https://aliabdi.app.n8n.cloud";
const MAX_BODY_BYTES = 128 * 1024; // 128 KiB is ample for order/auth webhook JSON

const ALLOWED_PATHS = ["/webhook/django-auth-event", "/webhook/order-paid", "/webhook/new-order-notify"];

const JSON_HEADERS = {
  "Content-Type": "application/json; charset=utf-8",
  "Cache-Control": "no-store",
  "X-Content-Type-Options": "nosniff",
};

function jsonResponse(data, status) {
  return new Response(JSON.stringify(data), { status, headers: JSON_HEADERS });
}

export default {
  async fetch(request, env, ctx) {
    const url = new URL(request.url);
    const path = url.pathname;

    // Health check
    if (request.method === "GET" && (path === "/" || path === "/health")) {
      return jsonResponse({ status: "ok", timestamp: new Date().toISOString() }, 200);
    }

    if (request.method !== "POST") {
      return jsonResponse({ error: "Method not allowed" }, 405);
    }

    if (!ALLOWED_PATHS.includes(path)) {
      return jsonResponse({ error: "Not found" }, 404);
    }

    const declaredLength = Number(request.headers.get("content-length") || "0");
    if (Number.isFinite(declaredLength) && declaredLength > MAX_BODY_BYTES) {
      return jsonResponse({ error: "Payload too large" }, 413);
    }

    // Read bounded body so chunked requests cannot exceed the cap either.
    const rawBody = await request.arrayBuffer();
    if (rawBody.byteLength > MAX_BODY_BYTES) {
      return jsonResponse({ error: "Payload too large" }, 413);
    }

    const upstreamHeaders = new Headers();
    upstreamHeaders.set("Content-Type", "application/json");
    const secret = request.headers.get("x-webhook-secret");
    if (secret) {
      upstreamHeaders.set("X-Webhook-Secret", secret);
    }

    const upstreamUrl = `${N8N_BASE_URL}${path}`;

    try {
      const response = await fetch(upstreamUrl, {
        method: "POST",
        headers: upstreamHeaders,
        body: rawBody,
        redirect: "manual",
      });

      const safeHeaders = new Headers(JSON_HEADERS);
      const contentType = response.headers.get("content-type");
      if (contentType) {
        safeHeaders.set("Content-Type", contentType);
      }
      // Surface rate-limit/retry hints from n8n without leaking Set-Cookie or internals.
      const retryAfter = response.headers.get("retry-after");
      if (retryAfter) {
        safeHeaders.set("Retry-After", retryAfter);
      }

      return new Response(response.body, {
        status: response.status,
        statusText: response.statusText,
        headers: safeHeaders,
      });
    } catch (err) {
      console.error("Upstream webhook fetch failed:", err);
      return jsonResponse({ error: "Upstream fetch failed" }, 502);
    }
  },
};
