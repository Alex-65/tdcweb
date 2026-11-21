# Locations API

Public, unauthenticated read endpoints for the venues. Source:
`backend/app/routes/api/locations.py`. Both endpoints return only active
locations (`is_active = 1`); there is no parameter that widens the result.

Every success response uses the envelope `{ "success": true, "data": ... }`
(`backend/app/utils/responses.py`).

## Language

The locale comes from the first language tag of the `Accept-Language` header
(`en`, `it`, `fr`, `es`); anything else, or no header, resolves to `en`.
`name` and `description` fall back from the requested locale to English, then
(for `name` only) to the base table value.

## Endpoints

### GET /api/locations

List the active locations, ordered by `sort_order` then `name`.

**Authentication:** None required

**Query parameters:** none. Unknown parameters are ignored; in particular
`?include_inactive=true` is not honoured and returns the same active-only
list (it used to include inactive rows). Listing inactive locations is left
to a future admin-gated endpoint.

**Response (200 OK):**
```json
{
  "success": true,
  "data": [
    {
      "id": 1,
      "slug": "dreamerscave",
      "name": "...",
      "mood": "cosmic",
      "capacity": 0,
      "hero_image": null,
      "description": null,
      "created_at": "2025-01-08T12:00:00"
    }
  ]
}
```

**Response Fields:**

| Field | Type | Description |
|-------|------|-------------|
| id | integer | Database id (order by this, not by key order) |
| slug | string | Lowercase slug, also the `data-location` theme value |
| name | string | Translated name |
| mood | string | `cosmic`, `warm` or `hybrid` (mapped from `mood_category`) |
| capacity | integer | `0` when unset |
| hero_image | string or null | From `hero_image_url` |
| description | string or null | Translated description |
| created_at | string or null | ISO 8601 |

### GET /api/locations/<slug>

One active location by slug.

**Authentication:** None required

**Response (200 OK):** `{ "success": true, "data": <Location> }`, same shape as
a list item.

**Response (404 Not Found):** the slug does not exist or the location is
inactive (the two cases are indistinguishable by design).

## Reaching the endpoint

Production: Apache proxies `/api/locations` to Flask (`:9500`). Development:
the explicit `routeRules.proxy` entries in `frontend/nuxt.config.ts` forward
`/api/locations` and `/api/locations/**` to Flask (`:9502`).
