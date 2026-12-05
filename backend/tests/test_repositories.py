"""Repository filtering, pagination, atomic multi-step, and cross-user isolation tests."""

from __future__ import annotations

from datetime import date

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai.rag.models import KnowledgeDocument
from app.ai.rag.repository import (
    SHARED_NAMESPACE,
    associate_chunk_vector_id,
    create_document_chunks,
    create_knowledge_document,
    get_authorized_chunk_by_vector,
    get_authorized_document,
    list_document_chunks,
    list_shared_documents,
    list_user_documents,
    update_document_status,
    user_namespace,
)
from app.db.exceptions import (
    DuplicateRecordError,
    InvalidDataError,
    OwnershipViolationError,
    RecordNotFoundError,
)
from app.modules.assistant.repository import (
    add_message,
    count_conversation_messages,
    create_conversation,
    delete_conversation,
    get_conversation,
    get_recent_conversation_messages,
    list_conversation_messages,
)
from app.modules.auth.repository import create_user
from app.modules.calendar.repository import (
    create_calendar_event,
    delete_calendar_event,
    get_calendar_event,
    list_events_for_date,
    list_events_in_range,
    list_monthly_events,
    update_calendar_event,
)
from app.modules.closet.repository import (
    create_clothing_item,
    deactivate_clothing_item,
    list_clothing_items,
    update_clothing_item,
)
from app.modules.preferences.models import Brand
from app.modules.preferences.repository import (
    add_user_brand,
    list_brands,
    list_user_brands,
    remove_user_brand,
    replace_user_brands,
    search_brands,
)
from app.modules.recommendations.models import Outfit
from app.modules.recommendations.repository import (
    create_outfit,
    get_outfit,
    list_outfits,
    replace_outfit_items,
    set_outfit_saved,
)
from app.modules.shopping.repository import (
    add_to_wishlist,
    list_products,
    list_wishlist,
    remove_from_wishlist,
    upsert_product,
)
from app.modules.style_dna.models import Aesthetic
from app.modules.style_dna.repository import (
    add_user_aesthetic,
    list_user_aesthetics,
    remove_user_aesthetic,
    replace_user_aesthetics,
)
from app.services.database_service import transaction_scope


def test_aesthetic_and_brand_association_operations(schema_session: Session) -> None:
    """User aesthetic and brand associations support add, duplicate reject, remove, replace."""
    with transaction_scope(schema_session):
        user = create_user(
            schema_session,
            name="Anya",
            email="anya@example.com",
            password_hash="hash_a",
        )
        a1 = Aesthetic(name="Minimalist")
        a2 = Aesthetic(name="Streetwear")
        a3 = Aesthetic(name="Classic")
        b1 = Brand(name="Uniqlo")
        b2 = Brand(name="Fabindia")
        b3 = Brand(name="Zara")
        schema_session.add_all([a1, a2, a3, b1, b2, b3])
        schema_session.flush()

        add_user_aesthetic(schema_session, user.id, a1.id)
        add_user_brand(schema_session, user.id, b1.id)

    with pytest.raises(DuplicateRecordError):
        add_user_aesthetic(schema_session, user.id, a1.id)

    with transaction_scope(schema_session):
        replaced_aes = replace_user_aesthetics(schema_session, user.id, [a2.id, a3.id])
        assert [a.name for a in replaced_aes] == ["Classic", "Streetwear"]
        assert remove_user_aesthetic(schema_session, user.id, a2.id) is True
        assert [a.name for a in list_user_aesthetics(schema_session, user.id)] == ["Classic"]

        assert len(search_brands(schema_session, "fab")) == 1
        assert len(list_brands(schema_session, limit=2, offset=0)) == 2
        replaced_brands = replace_user_brands(schema_session, user.id, [b2.id, b3.id])
        assert [b.name for b in replaced_brands] == ["Fabindia", "Zara"]
        assert remove_user_brand(schema_session, user.id, b3.id) is True
        assert [b.name for b in list_user_brands(schema_session, user.id)] == ["Fabindia"]


def test_wardrobe_filtering_and_pagination(schema_session: Session) -> None:
    """Wardrobe list filters by category, color, fabric, brand, search, and paginates."""
    with transaction_scope(schema_session):
        user = create_user(
            schema_session,
            name="Dev",
            email="dev@example.com",
            password_hash="hash_d",
        )
        brand = Brand(name="Uniqlo")
        schema_session.add(brand)
        schema_session.flush()

        for i in range(5):
            create_clothing_item(
                schema_session,
                user.id,
                name=f"Linen Shirt {i}",
                category="top",
                color="ivory",
                fabric="linen",
                brand_id=brand.id,
            )
        create_clothing_item(
            schema_session,
            user.id,
            name="Denim Jeans",
            category="bottom",
            color="indigo",
            fabric="denim",
        )

    assert len(list_clothing_items(schema_session, user.id, category="top", color="ivory")) == 5
    assert len(list_clothing_items(schema_session, user.id, fabric="denim")) == 1
    assert len(list_clothing_items(schema_session, user.id, brand_id=brand.id)) == 5
    assert len(list_clothing_items(schema_session, user.id, search_query="Jeans")) == 1

    page1 = list_clothing_items(schema_session, user.id, limit=2, offset=0)
    page2 = list_clothing_items(schema_session, user.id, limit=2, offset=2)
    assert len(page1) == 2 and len(page2) == 2
    assert {x.id for x in page1}.isdisjoint({x.id for x in page2})


def test_atomic_outfit_creation_rollback_and_cross_user_rejection(schema_session: Session) -> None:
    """Outfit creation validates ownership/active status atomically and rolls back invalid ops."""
    with transaction_scope(schema_session):
        alice = create_user(
            schema_session,
            name="Alice",
            email="alice_r@example.com",
            password_hash="hash_a",
        )
        bob = create_user(
            schema_session,
            name="Bob",
            email="bob_r@example.com",
            password_hash="hash_b",
        )
        a_top = create_clothing_item(schema_session, alice.id, name="A Top", category="top")
        a_bottom = create_clothing_item(schema_session, alice.id, name="A Bottom", category="bottom")
        a_inactive = create_clothing_item(schema_session, alice.id, name="A Old", category="top")
        deactivate_clothing_item(schema_session, alice.id, a_inactive.id)
        b_top = create_clothing_item(schema_session, bob.id, name="B Top", category="top")

    # Cross-user item rejected without creating partial outfit
    with pytest.raises(OwnershipViolationError):
        create_outfit(
            schema_session,
            alice.id,
            name="Cross User Outfit",
            clothing_item_ids=[a_top.id, b_top.id],
        )
    assert schema_session.scalars(select(Outfit).where(Outfit.user_id == alice.id)).all() == []

    # Inactive item rejected
    with pytest.raises(InvalidDataError):
        create_outfit(
            schema_session,
            alice.id,
            name="Inactive Item Outfit",
            clothing_item_ids=[a_top.id, a_inactive.id],
        )
    assert schema_session.scalars(select(Outfit).where(Outfit.user_id == alice.id)).all() == []

    # Valid atomic outfit creation
    with transaction_scope(schema_session):
        outfit = create_outfit(
            schema_session,
            alice.id,
            name="Weekend Look",
            occasion="casual",
            ai_reasoning="Clean everyday pairing.",
            is_saved=False,
            clothing_item_ids=[a_top.id, a_bottom.id],
        )
        set_outfit_saved(schema_session, alice.id, outfit.id, True)
        replace_outfit_items(schema_session, alice.id, outfit.id, [a_top.id])

    assert len(list_outfits(schema_session, alice.id, saved_only=True, occasion="casual")) == 1
    loaded = get_outfit(schema_session, alice.id, outfit.id)
    assert loaded is not None and len(loaded.outfit_items) == 1
    assert get_outfit(schema_session, bob.id, outfit.id) is None

    # Cross-user wardrobe update/delete rejected
    with pytest.raises(RecordNotFoundError):
        update_clothing_item(schema_session, bob.id, a_top.id, name="Hacked")


def test_conversation_chronological_order_and_cross_user_rejection(schema_session: Session) -> None:
    """Messages return chronologically and another user cannot read or append."""
    with transaction_scope(schema_session):
        alice = create_user(
            schema_session,
            name="Alice",
            email="alice_c@example.com",
            password_hash="hash_a",
        )
        bob = create_user(
            schema_session,
            name="Bob",
            email="bob_c@example.com",
            password_hash="hash_b",
        )
        conv = create_conversation(schema_session, alice.id, title="Monsoon Outfits")
        add_message(schema_session, alice.id, conv.id, role="user", content="Msg 1")
        add_message(schema_session, alice.id, conv.id, role="assistant", content="Msg 2")
        add_message(schema_session, alice.id, conv.id, role="user", content="Msg 3")

    all_msgs = list_conversation_messages(schema_session, alice.id, conv.id)
    assert [m.content for m in all_msgs] == ["Msg 1", "Msg 2", "Msg 3"]

    recent = get_recent_conversation_messages(schema_session, alice.id, conv.id, limit=2)
    assert [m.content for m in recent] == ["Msg 2", "Msg 3"]
    assert count_conversation_messages(schema_session, alice.id, conv.id) == 3

    assert get_conversation(schema_session, bob.id, conv.id) is None
    with pytest.raises(RecordNotFoundError):
        list_conversation_messages(schema_session, bob.id, conv.id)
    with pytest.raises(RecordNotFoundError):
        add_message(schema_session, bob.id, conv.id, role="user", content="Sneaky")
    with pytest.raises(RecordNotFoundError):
        delete_conversation(schema_session, bob.id, conv.id)


def test_product_filtering_and_wishlist_dedup(schema_session: Session) -> None:
    """Product filters require explicit currency for prices; wishlist rejects duplicates."""
    with transaction_scope(schema_session):
        user = create_user(
            schema_session,
            name="Sam",
            email="sam_s@example.com",
            password_hash="hash_s",
        )
        brand = Brand(name="Mango")
        schema_session.add(brand)
        schema_session.flush()

        p1 = upsert_product(
            schema_session,
            name="Demo Linen Shirt",
            category="top",
            product_url="https://example.com/p1",
            brand_id=brand.id,
            price=200000,
            currency="INR",
        )
        upsert_product(
            schema_session,
            name="Demo USD Jacket",
            category="outerwear",
            product_url="https://example.com/p2",
            price=5000,
            currency="USD",
        )
        add_to_wishlist(schema_session, user.id, p1.id)

    with pytest.raises(InvalidDataError):
        list_products(schema_session, min_price=100000)

    filtered = list_products(
        schema_session,
        category="top",
        brand_id=brand.id,
        search_query="Linen",
        min_price=100000,
        max_price=250000,
        currency="INR",
    )
    assert len(filtered) == 1 and filtered[0].id == p1.id

    with pytest.raises(DuplicateRecordError):
        add_to_wishlist(schema_session, user.id, p1.id)

    assert len(list_wishlist(schema_session, user.id)) == 1
    with transaction_scope(schema_session):
        assert remove_from_wishlist(schema_session, user.id, p1.id) is True
    assert list_wishlist(schema_session, user.id) == []


def test_calendar_date_filtering_and_cross_user_rejection(schema_session: Session) -> None:
    """Calendar supports date/range/monthly filtering and rejects cross-user outfits/access."""
    with transaction_scope(schema_session):
        alice = create_user(
            schema_session,
            name="Alice",
            email="alice_cal@example.com",
            password_hash="hash_a",
        )
        bob = create_user(
            schema_session,
            name="Bob",
            email="bob_cal@example.com",
            password_hash="hash_b",
        )
        outfit_a = create_outfit(schema_session, alice.id, name="Alice Outfit")
        e1 = create_calendar_event(
            schema_session,
            alice.id,
            outfit_id=outfit_a.id,
            title="Event 1",
            event_date=date(2026, 12, 10),
        )
        e2 = create_calendar_event(
            schema_session,
            alice.id,
            outfit_id=outfit_a.id,
            title="Event 2",
            event_date=date(2026, 12, 20),
        )
        update_calendar_event(schema_session, alice.id, e1.id, occasion="work")

    assert len(list_events_for_date(schema_session, alice.id, date(2026, 12, 10))) == 1
    assert len(list_events_in_range(schema_session, alice.id, date(2026, 12, 1), date(2026, 12, 15))) == 1
    assert len(list_monthly_events(schema_session, alice.id, 2026, 12)) == 2

    with pytest.raises(OwnershipViolationError):
        create_calendar_event(
            schema_session,
            bob.id,
            outfit_id=outfit_a.id,
            title="Hijacked",
            event_date=date(2026, 12, 10),
        )
    assert get_calendar_event(schema_session, bob.id, e2.id) is None
    with pytest.raises(RecordNotFoundError):
        delete_calendar_event(schema_session, bob.id, e2.id)


def test_rag_shared_private_access_and_namespace_validation(schema_session: Session) -> None:
    """RAG repository isolates private user docs/namespaces and guards indexed status."""
    with transaction_scope(schema_session):
        alice = create_user(
            schema_session,
            name="Alice",
            email="alice_rag@example.com",
            password_hash="hash_a",
        )
        bob = create_user(
            schema_session,
            name="Bob",
            email="bob_rag@example.com",
            password_hash="hash_b",
        )

    # Untrusted caller cannot create shared knowledge document
    with pytest.raises(OwnershipViolationError):
        create_knowledge_document(schema_session, title="Shared Untrusted", user_id=None)

    with transaction_scope(schema_session):
        shared_doc = create_knowledge_document(
            schema_session,
            title="Shared Guide",
            user_id=None,
            trusted_internal=True,
        )
        alice_doc = create_knowledge_document(
            schema_session,
            title="Alice Private Guide",
            user_id=alice.id,
        )
        shared_chunks = create_document_chunks(
            schema_session,
            shared_doc.id,
            [{"chunk_index": 0, "chunk_text": "Linen breathes well."}],
            trusted_internal=True,
        )
        alice_chunks = create_document_chunks(
            schema_session,
            alice_doc.id,
            [{"chunk_index": 0, "chunk_text": "Alice prefers olive."}],
            user_id=alice.id,
        )
        associate_chunk_vector_id(
            schema_session, shared_chunks[0].id, 1, trusted_internal=True
        )
        associate_chunk_vector_id(
            schema_session, alice_chunks[0].id, 1, user_id=alice.id
        )

    # Cannot mark indexed without external_indexing_succeeded=True
    with pytest.raises(InvalidDataError):
        update_document_status(
            schema_session, alice_doc.id, "indexed", user_id=alice.id
        )

    with transaction_scope(schema_session):
        update_document_status(
            schema_session,
            alice_doc.id,
            "indexed",
            user_id=alice.id,
            external_indexing_succeeded=True,
        )

    # Namespace mismatch rejected
    with pytest.raises(OwnershipViolationError):
        create_document_chunks(
            schema_session,
            alice_doc.id,
            [{"chunk_index": 1, "chunk_text": "Bad ns", "index_namespace": SHARED_NAMESPACE}],
            user_id=alice.id,
        )

    assert len(list_shared_documents(schema_session)) == 1
    assert len(list_user_documents(schema_session, alice.id)) == 1
    assert get_authorized_document(schema_session, shared_doc.id, user_id=bob.id) is not None
    assert get_authorized_document(schema_session, alice_doc.id, user_id=bob.id) is None

    with pytest.raises(RecordNotFoundError):
        list_document_chunks(schema_session, alice_doc.id, user_id=bob.id)

    assert (
        get_authorized_chunk_by_vector(
            schema_session,
            index_namespace=user_namespace(alice.id),
            vector_id=1,
            user_id=alice.id,
        )
        is not None
    )
    with pytest.raises(OwnershipViolationError):
        get_authorized_chunk_by_vector(
            schema_session,
            index_namespace=user_namespace(alice.id),
            vector_id=1,
            user_id=bob.id,
        )
