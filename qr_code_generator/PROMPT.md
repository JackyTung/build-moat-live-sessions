# QR Code Generator Prototype

## System Requirements

Build a dynamic QR code system where:
- Users submit a long URL and get back a short URL token + QR code image
- The QR code encodes a short URL that redirects (302) to the original URL via your server
- Users can modify the target URL after QR code creation
- Users can delete a QR code (soft delete)
- Users can optionally set an expiration timestamp on create or update
- Deleted or expired links return appropriate HTTP status codes
- URL validation: format check, normalization, malicious URL blocking

## Design Questions

Answer these before you start coding:

1. **Static vs Dynamic QR Code:** Why does this system use dynamic QR codes (encode short URL) instead of static (encode original URL directly)? When would you choose static instead?

   **Answer:** This system uses dynamic QR codes because the QR code stores a short URL controlled by our server, not the final destination URL. That gives us a layer of indirection: we can update the destination later, track scans, expire links, and soft delete links without reprinting or redistributing the QR code. I would choose a static QR code when the destination is permanent, analytics are not needed, and the simplest possible system is preferred, for example a QR code printed on a personal business card that always points to the same website.

2. **Token Generation:** How will you generate short URL tokens? What happens when two different URLs produce the same token? How does collision probability change as the number of tokens grows?

   **Answer:** I would generate a short, URL-safe token using a large source of entropy, then encode it with Base62 so it only contains letters and numbers. In this prototype, the reference approach hashes the normalized URL plus a varying nonce with SHA-256, converts the digest to Base62, then truncates it to a fixed length such as 7 characters. Before saving, the system checks whether the token already exists. If two different URLs produce the same token, that is a collision, so the system retries with a different nonce until it finds an unused token. Collision probability grows as more tokens are created because the available token space fills up. It follows the birthday problem: even when the space is large, collisions become more likely as the number of generated tokens increases.

3. **Redirect Strategy:** Why 302 (temporary) instead of 301 (permanent)? What are the trade-offs for analytics, URL modification, and latency?

   **Answer:** A 302 temporary redirect is better here because the destination URL can change after the QR code is created. Browsers, crawlers, and intermediary caches are less likely to permanently cache a 302 than a 301, so each scan is more likely to hit our server. That lets us record analytics and always redirect to the latest target. A 301 permanent redirect can improve latency because clients may cache the final destination and skip our server later, but that hurts analytics and can make URL updates unreliable. For dynamic QR codes, correctness and tracking matter more than the small latency win from permanent caching.

4. **URL Normalization:** What normalization rules do you need? Why is `http://Example.com/` and `https://example.com` potentially the same URL?

   **Answer:** The system should normalize URLs before generating tokens or storing mappings. Useful rules include trimming whitespace, requiring `http` or `https`, lowercasing the scheme and hostname, removing an unnecessary trailing slash, optionally upgrading `http` to `https`, rejecting blocked or suspicious domains, and enforcing a maximum length. `http://Example.com/` and `https://example.com` are potentially the same intended destination because hostnames are case-insensitive, the trailing slash often represents the root path, and many sites automatically redirect from HTTP to HTTPS. Normalization avoids creating duplicate QR codes for URLs that effectively point to the same place.

5. **Error Semantics:** What should happen when someone scans a deleted link vs a non-existent link? Should the HTTP status codes be different?

   **Answer:** Yes, the status codes should be different. A non-existent token should return `404 Not Found` because the server has no record of that link. A deleted or expired token should return `410 Gone` because the server knows the link existed, but it is no longer available. This distinction is useful for debugging, client behavior, and analytics. It also communicates clearer intent: `404` means unknown, while `410` means intentionally unavailable.

## Verification

Your prototype should pass all of these:

```bash
# Create a QR code
curl -X POST http://localhost:8000/api/qr/create \
  -H "Content-Type: application/json" \
  -d '{"url": "https://example.com"}'
# → 200, returns {"token": "...", "short_url": "...", "qr_code_url": "...", "original_url": "..."}

# Redirect
curl -o /dev/null -w "%{http_code}" http://localhost:8000/r/{token}
# → 302

# Get info
curl http://localhost:8000/api/qr/{token}
# → 200, returns token metadata

# Update target URL
curl -X PATCH http://localhost:8000/api/qr/{token} \
  -H "Content-Type: application/json" \
  -d '{"url": "https://new-url.com"}'
# → 200

# Redirect now goes to new URL
curl -o /dev/null -w "%{redirect_url}" http://localhost:8000/r/{token}
# → https://new-url.com

# Delete
curl -X DELETE http://localhost:8000/api/qr/{token}
# → 200

# Redirect after delete
curl -o /dev/null -w "%{http_code}" http://localhost:8000/r/{token}
# → 410

# Non-existent token
curl -o /dev/null -w "%{http_code}" http://localhost:8000/r/INVALID
# → 404

# QR code image
# (create a new one first, then)
curl -o /dev/null -w "%{http_code} %{content_type}" http://localhost:8000/api/qr/{token}/image
# → 200 image/png

# Analytics
curl http://localhost:8000/api/qr/{token}/analytics
# → 200, returns {"token": "...", "total_scans": N, "scans_by_day": [...]}
```

## Suggested Tech Stack

Python + FastAPI recommended, but you may use any language/framework.
