from __future__ import annotations

from datetime import date
from typing import Any, Callable

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from state import MockUser, _utc_iso, mock_state


class _StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class ConversationCreate(_StrictModel):
    title: str | None = Field(default=None, min_length=1, max_length=120)


class MessageCreate(_StrictModel):
    content: str = Field(..., min_length=1, max_length=1000)
    image_url: str | None = Field(default=None, min_length=1, max_length=500)

    @field_validator("content")
    @classmethod
    def require_non_empty_content(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Message content cannot be blank")
        return value.strip()


class CalendarEventCreate(_StrictModel):
    outfit_id: int = Field(..., ge=1)
    title: str = Field(..., min_length=1, max_length=120)
    event_date: date
    occasion: str | None = Field(default=None, min_length=1, max_length=80)
    notes: str = Field(default="", max_length=500)


class CalendarEventUpdate(_StrictModel):
    outfit_id: int | None = Field(default=None, ge=1)
    title: str | None = Field(default=None, min_length=1, max_length=120)
    event_date: date | None = None
    occasion: str | None = Field(default=None, min_length=1, max_length=80)
    notes: str | None = Field(default=None, max_length=500)


def _paginate(items: list[dict[str, Any]], limit: int, offset: int) -> dict[str, Any]:
    total = len(items)
    return {
        "items": items[offset : offset + limit],
        "total": total,
        "limit": limit,
        "offset": offset,
    }


def _get_owned_conversation(user_id: str, conversation_id: int) -> dict[str, Any]:
    conv = mock_state.conversations_by_id.get(conversation_id)
    if not conv or conv["user_id"] != user_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found",
        )
    return conv


def _get_owned_outfit_summary(user_id: str, outfit_id: int) -> dict[str, Any]:
    outfit = mock_state.outfits_by_id.get(outfit_id)
    if not outfit or outfit["user_id"] != user_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Referenced outfit not found",
        )
    return outfit


def _get_owned_calendar_event(user_id: str, event_id: int) -> dict[str, Any]:
    event = mock_state.calendar_events_by_id.get(event_id)
    if not event or event["user_id"] != user_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Calendar event not found",
        )
    return event


def _format_conversation_summary(conv: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": conv["id"],
        "user_id": conv["user_id"],
        "title": conv["title"],
        "message_count": len(conv["messages"]),
        "is_mock": True,
        "source": "mock-simulated-assistant",
        "created_at": conv["created_at"],
        "updated_at": conv["updated_at"],
    }


def _format_product(product: dict[str, Any]) -> dict[str, Any]:
    brand = mock_state.brands.get(product["brand_id"])
    return {
        "id": product["id"],
        "brand_id": product["brand_id"],
        "brand": brand["name"] if brand else None,
        "name": product["name"],
        "category": product["category"],
        "color": product["color"],
        "fabric": product["fabric"],
        "description": product["description"],
        "price": product["price"],
        "currency": product["currency"],
        "tags": list(product["tags"]),
        "product_url": product["product_url"],
        "image_url": product["image_url"],
        "is_mock": True,
        "is_verified": False,
        "source": product["source"],
    }


def _format_calendar_event(event: dict[str, Any]) -> dict[str, Any]:
    outfit = mock_state.outfits_by_id.get(event["outfit_id"])
    return {
        "id": event["id"],
        "user_id": event["user_id"],
        "outfit_id": event["outfit_id"],
        "outfit_name": outfit["name"] if outfit else None,
        "title": event["title"],
        "event_date": event["event_date"],
        "occasion": event["occasion"],
        "notes": event["notes"],
        "created_at": event["created_at"],
        "updated_at": event["updated_at"],
    }


def _generate_simulated_assistant_reply(user_id: str, user_text: str) -> str:
    style_dna = mock_state.style_dna_by_user.get(user_id, {})
    prefs = mock_state.preferences_by_user.get(user_id, {})
    active_closet = sorted(
        [
            item
            for item in mock_state.closet_by_id.values()
            if item["user_id"] == user_id and item["is_active"]
        ],
        key=lambda entry: entry["id"],
    )

    preferred_colors = style_dna.get("preferred_colors") or ["ivory", "navy"]
    preferred_fabrics = prefs.get("preferred_fabrics") or ["cotton", "linen"]
    preferred_fit = prefs.get("preferred_fit") or "relaxed"
    closet_names = [item["name"] for item in active_closet[:3]]

    q = user_text.lower()
    advice_parts: list[str] = []

    if any(k in q for k in ("color", "colour", "palette", "shade", "match")):
        advice_parts.append(
            f"Stick to your Style DNA palette ({', '.join(preferred_colors)}) for cohesive mixing."
        )
    if any(k in q for k in ("occasion", "work", "office", "casual", "festive", "formal", "travel", "party")):
        matching = [
            item["name"]
            for item in active_closet
            if any(tag.lower() in q for tag in item.get("tags", []))
        ]
        chosen = matching[:3] or closet_names
        if chosen:
            advice_parts.append(
                f"For that occasion, build around {', '.join(chosen)} from your closet."
            )
    if any(k in q for k in ("comfort", "fabric", "fit", "breathable", "summer", "hot", "warm")):
        advice_parts.append(
            f"Prioritize {', '.join(preferred_fabrics)} in a {preferred_fit} fit to match your comfort settings."
        )
    if any(k in q for k in ("combine", "combination", "pair", "outfit", "wear", "style")):
        if len(closet_names) >= 2:
            advice_parts.append(
                f"Try pairing {' + '.join(closet_names)} as a balanced base look."
            )
        else:
            advice_parts.append(
                "Add at least a top and bottom to your closet so combinations can use your saved pieces."
            )

    if not advice_parts:
        closet_note = (
            f"You currently have {len(active_closet)} active closet item(s) including {', '.join(closet_names)}."
            if active_closet
            else "Your active closet is currently empty."
        )
        advice_parts.append(
            f"Based on your preferences ({', '.join(preferred_fabrics)}, {preferred_fit} fit, "
            f"colors: {', '.join(preferred_colors)}), {closet_note}"
        )

    return "[SIMULATED ASSISTANT — Mock Development Response] " + " ".join(advice_parts)


def create_phase4c_router(get_current_user: Callable[..., MockUser]) -> APIRouter:
    """Create Phase 4C endpoints for assistant, shopping, wishlist, and calendar."""
    router = APIRouter(prefix="/api")

    # ------------------------------------------------------------------
    # 1. AI Personal Fashion Assistant
    # ------------------------------------------------------------------

    @router.get("/conversations", tags=["assistant"])
    def list_conversations(
        limit: int = Query(default=20, ge=1, le=100),
        offset: int = Query(default=0, ge=0),
        current_user: MockUser = Depends(get_current_user),
    ) -> dict[str, Any]:
        convs = [
            _format_conversation_summary(conv)
            for conv in sorted(mock_state.conversations_by_id.values(), key=lambda c: c["id"])
            if conv["user_id"] == current_user.id
        ]
        return _paginate(convs, limit, offset)

    @router.post("/conversations", status_code=status.HTTP_201_CREATED, tags=["assistant"])
    def create_conversation(
        payload: ConversationCreate,
        current_user: MockUser = Depends(get_current_user),
    ) -> dict[str, Any]:
        cid = mock_state.next_conversation_id()
        now = _utc_iso()
        conv = {
            "id": cid,
            "user_id": current_user.id,
            "title": payload.title or f"Styling Session #{cid}",
            "messages": [],
            "is_mock": True,
            "source": "mock-simulated-assistant",
            "created_at": now,
            "updated_at": now,
        }
        mock_state.conversations_by_id[cid] = conv
        return _format_conversation_summary(conv)

    @router.get("/conversations/{conversation_id}", tags=["assistant"])
    def get_conversation(
        conversation_id: int,
        current_user: MockUser = Depends(get_current_user),
    ) -> dict[str, Any]:
        conv = _get_owned_conversation(current_user.id, conversation_id)
        summary = _format_conversation_summary(conv)
        summary["messages"] = list(conv["messages"])
        return summary

    @router.delete("/conversations/{conversation_id}", tags=["assistant"])
    def delete_conversation(
        conversation_id: int,
        current_user: MockUser = Depends(get_current_user),
    ) -> dict[str, Any]:
        _get_owned_conversation(current_user.id, conversation_id)
        mock_state.conversations_by_id.pop(conversation_id, None)
        return {"message": "Conversation deleted", "id": conversation_id}

    @router.get("/conversations/{conversation_id}/messages", tags=["assistant"])
    def list_conversation_messages(
        conversation_id: int,
        limit: int = Query(default=50, ge=1, le=200),
        offset: int = Query(default=0, ge=0),
        current_user: MockUser = Depends(get_current_user),
    ) -> dict[str, Any]:
        conv = _get_owned_conversation(current_user.id, conversation_id)
        msgs = list(conv["messages"])
        return _paginate(msgs, limit, offset)

    @router.post(
        "/conversations/{conversation_id}/messages",
        status_code=status.HTTP_201_CREATED,
        tags=["assistant"],
    )
    def send_conversation_message(
        conversation_id: int,
        payload: MessageCreate,
        current_user: MockUser = Depends(get_current_user),
    ) -> dict[str, Any]:
        conv = _get_owned_conversation(current_user.id, conversation_id)
        now = _utc_iso()
        user_msg = {
            "id": mock_state.next_message_id(),
            "conversation_id": conversation_id,
            "role": "user",
            "content": payload.content,
            "image_url": payload.image_url,
            "is_mock": False,
            "source": "user",
            "created_at": now,
        }
        reply_text = _generate_simulated_assistant_reply(current_user.id, payload.content)
        assistant_msg = {
            "id": mock_state.next_message_id(),
            "conversation_id": conversation_id,
            "role": "assistant",
            "content": reply_text,
            "image_url": None,
            "is_mock": True,
            "source": "mock-simulated-assistant",
            "created_at": _utc_iso(),
        }
        conv["messages"].extend([user_msg, assistant_msg])
        conv["updated_at"] = assistant_msg["created_at"]
        return {
            "conversation_id": conversation_id,
            "user_message": user_msg,
            "assistant_message": assistant_msg,
            "is_mock": True,
            "source": "mock-simulated-assistant",
        }

    # ------------------------------------------------------------------
    # 2. Shopping Recommendations & Fictional Product Catalog
    # ------------------------------------------------------------------

    @router.get("/products", tags=["shopping"])
    def list_products(
        category: str | None = Query(default=None, max_length=60),
        brand_id: int | None = Query(default=None, ge=1),
        search: str | None = Query(default=None, max_length=100),
        min_price: int | None = Query(default=None, ge=0),
        max_price: int | None = Query(default=None, ge=0),
        currency: str | None = Query(default=None, min_length=3, max_length=3),
        limit: int = Query(default=20, ge=1, le=100),
        offset: int = Query(default=0, ge=0),
    ) -> dict[str, Any]:
        if min_price is not None and max_price is not None and max_price < min_price:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="max_price must be greater than or equal to min_price",
            )

        products = [mock_state.products[pid] for pid in sorted(mock_state.products)]
        if category:
            cat_term = category.strip().lower()
            products = [p for p in products if p["category"].lower() == cat_term]
        if brand_id is not None:
            products = [p for p in products if p["brand_id"] == brand_id]
        if currency:
            cur_term = currency.strip().upper()
            products = [p for p in products if p["currency"].upper() == cur_term]
        if min_price is not None:
            products = [p for p in products if p["price"] >= min_price]
        if max_price is not None:
            products = [p for p in products if p["price"] <= max_price]
        if search:
            q = search.strip().lower()
            filtered: list[dict[str, Any]] = []
            for p in products:
                brand_name = (mock_state.brands.get(p["brand_id"]) or {}).get("name", "").lower()
                if (
                    q in p["name"].lower()
                    or q in p["description"].lower()
                    or q in p["category"].lower()
                    or q in p["color"].lower()
                    or q in p["fabric"].lower()
                    or q in brand_name
                ):
                    filtered.append(p)
            products = filtered

        formatted = [_format_product(p) for p in products]
        return _paginate(formatted, limit, offset)

    @router.get("/products/recommendations", tags=["shopping"])
    def get_product_recommendations(
        category: str | None = Query(default=None, max_length=60),
        limit: int = Query(default=10, ge=1, le=50),
        offset: int = Query(default=0, ge=0),
        current_user: MockUser = Depends(get_current_user),
    ) -> dict[str, Any]:
        prefs = mock_state.preferences_by_user.get(current_user.id, {})
        style_dna = mock_state.style_dna_by_user.get(current_user.id, {})

        pref_fabrics = {f.lower() for f in prefs.get("preferred_fabrics", [])}
        pref_colors = {c.lower() for c in style_dna.get("preferred_colors", [])}
        pref_brands = set(prefs.get("brand_ids", []))
        budget_min = prefs.get("budget_min")
        budget_max = prefs.get("budget_max")

        candidates = list(mock_state.products.values())
        if category:
            cat_term = category.strip().lower()
            candidates = [p for p in candidates if p["category"].lower() == cat_term]

        scored: list[tuple[int, int, dict[str, Any], list[str]]] = []
        for product in candidates:
            score = 0
            reasons: list[str] = []
            if product["fabric"].lower() in pref_fabrics:
                score += 3
                reasons.append(f"Matches preferred fabric ({product['fabric']})")
            if product["color"].lower() in pref_colors:
                score += 3
                reasons.append(f"Matches Style DNA color ({product['color']})")
            if product["brand_id"] in pref_brands:
                score += 2
                reasons.append("Matches selected brand preference")
            in_budget = True
            if budget_min is not None and product["price"] < budget_min:
                in_budget = False
            if budget_max is not None and budget_max > 0 and product["price"] > budget_max:
                in_budget = False
            if in_budget and (budget_min is not None or (budget_max is not None and budget_max > 0)):
                score += 2
                reasons.append("Within INR budget range")
            if not reasons:
                reasons.append("Fictional catalog baseline match")
            scored.append((-score, product["id"], product, reasons))

        scored.sort(key=lambda row: (row[0], row[1]))
        enriched: list[dict[str, Any]] = []
        for neg_score, _, product, reasons in scored:
            item = _format_product(product)
            item["match_score"] = -neg_score
            item["match_reasons"] = reasons
            item["recommendation_source"] = "mock-deterministic-shopping-engine"
            enriched.append(item)

        page = _paginate(enriched, limit, offset)
        page["is_mock"] = True
        page["source"] = "mock-deterministic-shopping-engine"
        page["note"] = "Fictional catalog items with simulated INR minor-unit pricing; not live retail data."
        return page

    @router.get("/products/{product_id}", tags=["shopping"])
    def get_product(product_id: int) -> dict[str, Any]:
        product = mock_state.products.get(product_id)
        if not product:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")
        return _format_product(product)

    # ------------------------------------------------------------------
    # 3. Wishlist
    # ------------------------------------------------------------------

    @router.get("/wishlist", tags=["wishlist"])
    def get_wishlist(
        limit: int = Query(default=20, ge=1, le=100),
        offset: int = Query(default=0, ge=0),
        current_user: MockUser = Depends(get_current_user),
    ) -> dict[str, Any]:
        product_ids = mock_state.wishlist_by_user.setdefault(current_user.id, [])
        items = [
            _format_product(mock_state.products[pid])
            for pid in product_ids
            if pid in mock_state.products
        ]
        return _paginate(items, limit, offset)

    @router.post(
        "/wishlist/{product_id}",
        status_code=status.HTTP_201_CREATED,
        tags=["wishlist"],
    )
    def add_to_wishlist(
        product_id: int,
        current_user: MockUser = Depends(get_current_user),
    ) -> dict[str, Any]:
        product = mock_state.products.get(product_id)
        if not product:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")
        product_ids = mock_state.wishlist_by_user.setdefault(current_user.id, [])
        if product_id in product_ids:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Product is already in your wishlist",
            )
        product_ids.append(product_id)
        return {
            "message": "Product added to wishlist",
            "item": _format_product(product),
            "total_items": len(product_ids),
        }

    @router.delete("/wishlist/{product_id}", tags=["wishlist"])
    def remove_from_wishlist(
        product_id: int,
        current_user: MockUser = Depends(get_current_user),
    ) -> dict[str, Any]:
        if product_id not in mock_state.products:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")
        product_ids = mock_state.wishlist_by_user.setdefault(current_user.id, [])
        if product_id not in product_ids:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Product not found in your wishlist",
            )
        product_ids.remove(product_id)
        return {
            "message": "Product removed from wishlist",
            "product_id": product_id,
            "total_items": len(product_ids),
        }

    # ------------------------------------------------------------------
    # 4. Outfit Calendar
    # ------------------------------------------------------------------

    @router.get("/calendar/events", tags=["calendar"])
    def list_calendar_events(
        start_date: date | None = Query(default=None),
        end_date: date | None = Query(default=None),
        occasion: str | None = Query(default=None, max_length=80),
        limit: int = Query(default=20, ge=1, le=100),
        offset: int = Query(default=0, ge=0),
        current_user: MockUser = Depends(get_current_user),
    ) -> dict[str, Any]:
        if start_date and end_date and end_date < start_date:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="end_date must be greater than or equal to start_date",
            )

        events = [
            ev
            for ev in mock_state.calendar_events_by_id.values()
            if ev["user_id"] == current_user.id
        ]
        if start_date:
            start_str = start_date.isoformat()
            events = [ev for ev in events if ev["event_date"] >= start_str]
        if end_date:
            end_str = end_date.isoformat()
            events = [ev for ev in events if ev["event_date"] <= end_str]
        if occasion:
            occ_term = occasion.strip().lower()
            events = [
                ev for ev in events if (ev.get("occasion") or "").lower() == occ_term
            ]

        events.sort(key=lambda ev: (ev["event_date"], ev["id"]))
        formatted = [_format_calendar_event(ev) for ev in events]
        return _paginate(formatted, limit, offset)

    @router.post(
        "/calendar/events",
        status_code=status.HTTP_201_CREATED,
        tags=["calendar"],
    )
    def create_calendar_event(
        payload: CalendarEventCreate,
        current_user: MockUser = Depends(get_current_user),
    ) -> dict[str, Any]:
        outfit = _get_owned_outfit_summary(current_user.id, payload.outfit_id)
        eid = mock_state.next_calendar_id()
        now = _utc_iso()
        record = {
            "id": eid,
            "user_id": current_user.id,
            "outfit_id": outfit["id"],
            "title": payload.title,
            "event_date": payload.event_date.isoformat(),
            "occasion": payload.occasion.lower() if payload.occasion else outfit.get("occasion"),
            "notes": payload.notes,
            "created_at": now,
            "updated_at": now,
        }
        mock_state.calendar_events_by_id[eid] = record
        return _format_calendar_event(record)

    @router.get("/calendar/events/{event_id}", tags=["calendar"])
    def get_calendar_event(
        event_id: int,
        current_user: MockUser = Depends(get_current_user),
    ) -> dict[str, Any]:
        event = _get_owned_calendar_event(current_user.id, event_id)
        return _format_calendar_event(event)

    @router.patch("/calendar/events/{event_id}", tags=["calendar"])
    def update_calendar_event(
        event_id: int,
        payload: CalendarEventUpdate,
        current_user: MockUser = Depends(get_current_user),
    ) -> dict[str, Any]:
        event = _get_owned_calendar_event(current_user.id, event_id)
        updates = payload.model_dump(exclude_unset=True)
        if "outfit_id" in updates and updates["outfit_id"] is not None:
            _get_owned_outfit_summary(current_user.id, updates["outfit_id"])
            event["outfit_id"] = updates["outfit_id"]
        if "title" in updates and updates["title"] is not None:
            event["title"] = updates["title"]
        if "event_date" in updates and updates["event_date"] is not None:
            event["event_date"] = updates["event_date"].isoformat()
        if "occasion" in updates:
            event["occasion"] = (
                updates["occasion"].lower() if updates["occasion"] is not None else None
            )
        if "notes" in updates and updates["notes"] is not None:
            event["notes"] = updates["notes"]
        event["updated_at"] = _utc_iso()
        return _format_calendar_event(event)

    @router.delete("/calendar/events/{event_id}", tags=["calendar"])
    def delete_calendar_event(
        event_id: int,
        current_user: MockUser = Depends(get_current_user),
    ) -> dict[str, Any]:
        _get_owned_calendar_event(current_user.id, event_id)
        mock_state.calendar_events_by_id.pop(event_id, None)
        return {"message": "Calendar event deleted", "id": event_id}

    return router
