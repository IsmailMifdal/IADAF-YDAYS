"""Conversations in PostgreSQL: migrations, ownership, erasure, retention.

Needs a disposable database: TEST_DATABASE_URL=postgresql+asyncpg://…
Skipped otherwise. The RAG pipeline is stubbed — no model is loaded.
"""

import json
import os
import time

import jwt as pyjwt
import pytest
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import text

pytestmark = pytest.mark.skipif(not os.environ.get("TEST_DATABASE_URL"), reason="TEST_DATABASE_URL not set")

SECRET = os.environ["INTERNAL_JWT_SECRET"]


def token(sub=None, scope=None):
    claims = {"iss": "iadaf-frontend", "aud": "iadaf-backend", "exp": int(time.time()) + 60}
    if sub:
        claims["sub"] = sub
    if scope:
        claims["scope"] = scope
    return {"Authorization": "Bearer " + pyjwt.encode(claims, SECRET, algorithm="HS256")}


@pytest.fixture(scope="module")
def env():
    from app.api.routes import alerts, chat, document_analysis, users
    from app.core.security import frontend_claims
    from app.models import database
    from app.services import chat_service

    async def fake_aquery(question, language, retrieval_query=None, dossier_state=None):
        return {"answer": "ok", "sources": []}

    async def fake_prepare(question, language, retrieval_query=None, dossier_state=None):
        return question, ["faq.json"]

    async def fake_astream(prompt):
        for piece in ("Bon", "jour"):
            yield piece

    chat_service.rag_service.aquery = fake_aquery
    chat_service.rag_service.prepare = fake_prepare
    chat_service.llm_service.astream = fake_astream
    app = FastAPI()
    protected = [Depends(frontend_claims)]
    app.include_router(chat.router, prefix="/ai", dependencies=protected)
    app.include_router(users.router, prefix="/ai", dependencies=protected)
    app.include_router(document_analysis.router, prefix="/ai", dependencies=protected)
    app.include_router(alerts.router, prefix="/ai", dependencies=protected)

    # One event loop for the whole module, as under uvicorn: pooled
    # connections are bound to the loop that opened them.
    with TestClient(app) as client:
        client.portal.call(database.run_migrations)
        client.portal.call(database.run_migrations)  # idempotent
        yield client, database


def sql(env, statement, **params):
    client, database = env

    async def run():
        async with database.engine.begin() as conn:  # commits writes
            result = await conn.execute(text(statement), params)
            return result.all() if result.returns_rows else []

    return client.portal.call(run)


def chat(client, headers, conversation_id=None):
    return client.post("/ai/chat", json={"message": "q", "conversation_id": conversation_id}, headers=headers)


def test_migrations_create_the_ai_schema(env):
    tables = {row[0] for row in sql(env, "select tablename from pg_tables where schemaname = 'ai'")}
    assert {"conversations", "messages", "alembic_version"} <= tables


def test_conversation_belongs_to_its_user(env):
    client, _ = env
    mine = chat(client, token("pg-u1")).json()["conversation_id"]
    assert chat(client, token("pg-u1"), mine).json()["conversation_id"] == mine
    assert chat(client, token("pg-u2"), mine).json()["conversation_id"] != mine
    anonymous = chat(client, token()).json()["conversation_id"]
    assert sql(env, "select user_id from ai.conversations where id = :id", id=anonymous) == [(None,)]


def test_streamed_answer_is_stored_whole(env):
    client, _ = env
    response = client.post("/ai/chat/stream", json={"message": "q"}, headers=token("pg-stream"))
    blocks = [block for block in response.text.split("\n\n") if block]
    assert [block.split("\n")[0] for block in blocks] == [
        "event: meta", "event: token", "event: token", "event: done",
    ]
    conversation = json.loads(blocks[0].split("data: ", 1)[1])["conversation_id"]

    rows = sql(env, "select role, content from ai.messages where conversation_id = :id order by created_at", id=conversation)
    assert rows == [("user", "q"), ("assistant", "Bonjour")]
    assert sql(env, "select user_id from ai.conversations where id = :id", id=conversation) == [("pg-stream",)]

    # Resuming someone else's conversation starts a new one, as with /chat.
    other = client.post(
        "/ai/chat/stream", json={"message": "q", "conversation_id": conversation}, headers=token("pg-other")
    ).text
    assert json.loads(other.split("data: ", 1)[1].split("\n", 1)[0])["conversation_id"] != conversation


def test_feedback_only_by_the_owner(env):
    client, _ = env
    answer = chat(client, token("pg-fb")).json()
    message_id = answer["message_id"]
    rate = lambda headers, rating: client.post(
        "/ai/feedback", json={"message_id": message_id, "rating": rating}, headers=headers
    ).status_code
    assert rate(token("pg-fb-other"), -1) == 404
    assert rate(token(), -1) == 404
    assert rate(token("pg-fb"), -1) == 204
    assert sql(env, "select feedback from ai.messages where id = :id", id=message_id) == [(-1,)]
    assert rate(token("pg-fb"), 0) == 204
    assert sql(env, "select feedback, feedback_at from ai.messages where id = :id", id=message_id) == [(None, None)]
    assert rate(token("pg-fb"), 2) == 422

    # The stream names its stored answer too.
    stream = client.post("/ai/chat/stream", json={"message": "q"}, headers=token("pg-fb")).text
    done = json.loads(stream.rstrip().rsplit("data: ", 1)[1])
    assert sql(env, "select role from ai.messages where id = :id", id=done["message_id"]) == [("assistant",)]


def test_stored_prechecks_belong_to_their_user_and_go_with_the_account(env):
    import uuid

    client, database = env
    mine, theirs = str(uuid.uuid4()), str(uuid.uuid4())
    for doc, user in ((mine, "pg-docs"), (theirs, "pg-docs-other")):
        client.portal.call(lambda d=doc, u=user: database.save_document_check(
            document_id=d, user_id=u, document_type="Passeport", category="identity", status="error",
            text_read=True, checks=[{"id": "expiry", "status": "error", "message": "Document expiré"}],
            suggested_slot=None))
    # Saved again: replaced, not duplicated.
    client.portal.call(lambda: database.save_document_check(
        document_id=mine, user_id="pg-docs", document_type="Passeport", category="identity", status="ok",
        text_read=True, checks=[], suggested_slot="Passeport"))

    rows = client.get(f"/ai/documents/checks?ids={mine},{theirs}", headers=token("pg-docs")).json()
    assert [(r["documentId"], r["status"], r["suggestedSlot"]) for r in rows] == [(mine, "ok", "Passeport")]
    assert client.get(f"/ai/documents/checks?ids={mine}", headers=token()).status_code == 403
    assert client.get("/ai/documents/checks?ids=nope", headers=token("pg-docs")).status_code == 422

    client.delete("/ai/users/pg-docs/data", headers=token("pg-docs", "account:erase"))
    assert sql(env, "select count(*) from ai.document_checks where user_id = 'pg-docs'") == [(0,)]
    assert sql(env, "select count(*) from ai.document_checks where user_id = 'pg-docs-other'") == [(1,)]


def test_alerts_are_the_users_and_reminders_go_out_once(env):
    import uuid
    from datetime import date

    client, database = env
    permit, proof = str(uuid.uuid4()), str(uuid.uuid4())
    save = lambda **row: client.portal.call(lambda: database.save_document_check(
        user_id="pg-alerts", category="identity", status="ok", text_read=True, checks=[],
        suggested_slot=None, **row))
    save(document_id=permit, document_type="Titre de séjour", expires_on=date(2020, 1, 1), dated_on=None)
    save(document_id=proof, document_type="Justificatif de domicile", expires_on=None, dated_on=date(2020, 1, 1))

    mine = client.get("/ai/alerts", headers=token("pg-alerts")).json()
    assert [a["kind"] for a in mine] == ["residence_expired", "address_stale"]
    assert client.get("/ai/alerts", headers=token("pg-alerts-other")).json() == []

    # The claim needs the dedicated, account-less scope.
    assert client.post("/ai/alerts/claim", headers=token("pg-alerts")).status_code == 403
    assert client.post("/ai/alerts/claim", headers=token("pg-alerts", "alerts:send")).status_code == 403
    first = client.post("/ai/alerts/claim", headers=token(None, "alerts:send")).json()
    mine_claimed = [g for g in first if g["user_id"] == "pg-alerts"]
    assert [a["kind"] for a in mine_claimed[0]["alerts"]] == ["residence_expired"]  # e-mail: permit only
    second = client.post("/ai/alerts/claim", headers=token(None, "alerts:send")).json()
    assert not [g for g in second if g["user_id"] == "pg-alerts"]

    # A removed document takes its alerts with it.
    assert client.delete(f"/ai/documents/{permit}/check", headers=token("pg-alerts")).status_code == 204
    assert [a["kind"] for a in client.get("/ai/alerts", headers=token("pg-alerts")).json()] == ["address_stale"]


def test_erasure_cascades_to_messages(env):
    client, _ = env
    mine = chat(client, token("pg-erase")).json()["conversation_id"]
    assert client.delete("/ai/users/pg-erase/data", headers=token("pg-erase")).status_code == 403
    response = client.delete("/ai/users/pg-erase/data", headers=token("pg-erase", "account:erase"))
    assert response.json() == {"deleted_conversations": 1}
    assert sql(env, "select count(*) from ai.messages where conversation_id = :id", id=mine) == [(0,)]


def test_retention_purge(env):
    client, database = env
    stale = chat(client, token("pg-stale")).json()["conversation_id"]
    fresh = chat(client, token("pg-fresh")).json()["conversation_id"]
    sql(env, "update ai.conversations set updated_at = now() - interval '31 days' where id = :id", id=stale)

    assert client.portal.call(database.purge_expired_conversations, 30) >= 1
    remaining = {row[0] for row in sql(env, "select id from ai.conversations where id in (:a, :b)", a=stale, b=fresh)}
    assert remaining == {fresh}
