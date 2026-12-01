"""Critical API flows against an isolated PostgreSQL test database."""
import pytest
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from fastapi import HTTPException
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker
from sqlalchemy import event

from app.core.config import settings
from app.core.database import Base, engine
from app.core.rate_limit import limiter
from app.core.security import hash_password
from app.main import app
from app.models.user import User
from app.models.media import Media
from app.models.project import Project
from app.models.blog_post import BlogPost
from app.models.site_setting import SiteSetting
from app.models.contact_message import ContactMessage
from app.services.auth_service import issue_token_pair, rotate_refresh_token
from app.core.config import SecretStr


@pytest.fixture
def client(monkeypatch):
    database_url = settings.database_url
    if "test" not in database_url.lower():
        pytest.fail("API smoke tests require an isolated DATABASE_URL containing 'test'")

    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    limiter._storage.reset()
    monkeypatch.setattr(settings, "resend_api_key", SecretStr(""))
    monkeypatch.setattr(settings, "resend_from_email", "")
    monkeypatch.setattr(settings, "contact_notification_to", "")
    monkeypatch.setattr(settings, "contact_notification_dry_run", False)

    with TestClient(app) as test_client:
        yield test_client

    limiter._storage.reset()
    Base.metadata.drop_all(bind=engine)


def create_admin() -> tuple[str, str]:
    email = "smoke-admin@example.com"
    password = "Local-Smoke-Password-123!"
    test_session_factory = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    with test_session_factory() as db:
        db.add(
            User(
                email=email,
                password_hash=hash_password(password),
                role="admin",
                is_active=True,
            )
        )
        db.commit()
    return email, password


def login(client: TestClient) -> str:
    email, password = create_admin()
    response = client.post(
        "/api/admin/auth/login",
        json={"email": email, "password": password},
    )
    assert response.status_code == 200
    return response.json()["access_token"]


def test_temporary_client_ip_diagnostic_requires_admin_and_ignores_forwarded_header_by_default(
    client: TestClient, monkeypatch
):
    monkeypatch.setattr(settings, "trusted_proxy_hops", 0)
    endpoint = "/api/admin/diagnostics/client-ip"
    headers = {
        "X-Forwarded-For": "203.0.113.7, 198.51.100.9",
        "CF-Connecting-IP": "203.0.113.12",
        "X-Real-IP": "203.0.113.13",
        "Forwarded": "for=203.0.113.14;proto=https",
        "Cookie": "private-cookie=value",
    }

    assert client.get(endpoint, headers=headers).status_code == 401

    token = login(client)
    response = client.get(
        endpoint,
        headers={**headers, "Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200
    assert response.json() == {
        "resolved_client_ip": "testclient",
        "x_forwarded_for": "203.0.113.7, 198.51.100.9",
        "x_forwarded_for_entry_count": 2,
        "cf_connecting_ip": "203.0.113.12",
        "x_real_ip": "203.0.113.13",
        "forwarded": "for=203.0.113.14;proto=https",
    }
    assert "private-cookie" not in response.text
    assert "authorization" not in response.json()


def test_uvicorn_proxy_middleware_can_rewrite_client_before_app_hop_setting(monkeypatch):
    import asyncio

    from starlette.requests import Request
    from uvicorn.middleware.proxy_headers import ProxyHeadersMiddleware
    from app.core.rate_limit import get_client_ip

    monkeypatch.setattr(settings, "trusted_proxy_hops", 0)
    observed = []

    async def capture_scope(scope, receive, send):
        observed.append((scope["client"], get_client_ip(Request(scope))))

    async def probe(remote_client):
        scope = {
            "type": "http",
            "asgi": {"version": "3.0"},
            "http_version": "1.1",
            "method": "GET",
            "scheme": "http",
            "path": "/diagnostic-probe",
            "raw_path": b"/diagnostic-probe",
            "query_string": b"",
            "headers": [(b"x-forwarded-for", b"203.0.113.66")],
            "client": remote_client,
            "server": ("app", 8002),
        }
        middleware = ProxyHeadersMiddleware(capture_scope, trusted_hosts="127.0.0.1")
        await middleware(scope, lambda: None, lambda message: None)

    asyncio.run(probe(("127.0.0.1", 51000)))
    assert observed[-1] == (("203.0.113.66", 0), "203.0.113.66")

    asyncio.run(probe(("10.20.30.40", 51000)))
    assert observed[-1] == (("10.20.30.40", 51000), "10.20.30.40")


def test_account_login_backoff_is_generic_and_success_resets_it(client: TestClient):
    from datetime import datetime, timedelta, timezone

    from app.models.admin_login_throttle import AdminLoginThrottle
    from app.services.login_throttle import email_identifier

    email, password = create_admin()
    known_bad = client.post(
        "/api/admin/auth/login",
        headers={"CF-Connecting-IP": "198.51.100.20"},
        json={"email": email, "password": "incorrect-password"},
    )
    unknown_bad = client.post(
        "/api/admin/auth/login",
        json={"email": "unknown-account@example.com", "password": "incorrect-password"},
    )
    assert known_bad.status_code == unknown_bad.status_code == 401
    assert known_bad.json() == unknown_bad.json()

    with sessionmaker(bind=engine, autoflush=False, autocommit=False)() as db:
        known_key = email_identifier(email)
        unknown_key = email_identifier("unknown-account@example.com")
        known_record = db.get(AdminLoginThrottle, known_key)
        unknown_record = db.get(AdminLoginThrottle, unknown_key)
        assert known_record is not None and unknown_record is not None
        assert known_key != unknown_key
        assert email not in known_key and "unknown-account" not in unknown_key
        known_record.blocked_until = datetime.now(timezone.utc) + timedelta(seconds=60)
        unknown_record.blocked_until = datetime.now(timezone.utc) + timedelta(seconds=60)
        db.commit()

    known_blocked = client.post(
        "/api/admin/auth/login",
        headers={"CF-Connecting-IP": "198.51.100.21"},
        json={"email": email, "password": "incorrect-password"},
    )
    unknown_blocked = client.post(
        "/api/admin/auth/login",
        json={"email": "unknown-account@example.com", "password": "incorrect-password"},
    )
    assert known_blocked.status_code == unknown_blocked.status_code == 429
    assert known_blocked.json() == unknown_blocked.json()
    assert known_blocked.headers["retry-after"] == unknown_blocked.headers["retry-after"]

    with sessionmaker(bind=engine, autoflush=False, autocommit=False)() as db:
        db.get(AdminLoginThrottle, known_key).blocked_until = datetime.now(timezone.utc) - timedelta(seconds=1)
        db.commit()

    success = client.post("/api/admin/auth/login", json={"email": email, "password": password})
    assert success.status_code == 200
    with sessionmaker(bind=engine, autoflush=False, autocommit=False)() as db:
        assert db.get(AdminLoginThrottle, known_key) is None


def test_request_log_contains_resolved_client_ip(client: TestClient, caplog):
    import json
    import logging

    from app.core.logging import JsonFormatter

    caplog.set_level(logging.INFO, logger="portfolio.http")
    response = client.get("/live")
    assert response.status_code == 200

    record = next(
        record
        for record in caplog.records
        if record.name == "portfolio.http" and getattr(record, "path", None) == "/live"
    )
    assert record.client_ip == "testclient"
    assert json.loads(JsonFormatter().format(record))["client_ip"] == "testclient"


def test_health_and_public_reads(client: TestClient):
    admin_email, _ = create_admin()
    health = client.get("/health")
    assert health.status_code == 200
    assert health.json()["database"] == "connected"
    assert health.json()["checked_at"].endswith("+00:00")
    live = client.get("/live")
    assert live.status_code == 200
    assert live.headers["x-content-type-options"] == "nosniff"
    assert live.headers["x-frame-options"] == "DENY"
    assert live.headers["referrer-policy"] == "strict-origin-when-cross-origin"
    assert client.get("/ready").status_code == 200
    projects = client.get("/api/projects/")
    posts = client.get("/api/blog-posts/")
    resume = client.get("/api/resume/")
    assert projects.status_code == posts.status_code == resume.status_code == 200
    for public_response in (projects, posts, resume):
        assert public_response.headers["cache-control"] == "public, max-age=0, must-revalidate"
        assert public_response.headers["etag"].startswith('"')
    assert not posts.json() or "content" not in posts.json()[0]
    preflight = client.options(
        "/api/projects/",
        headers={"Origin": "http://localhost:3001", "Access-Control-Request-Method": "GET"},
    )
    assert preflight.status_code == 200
    assert preflight.headers["access-control-max-age"] == "600"
    public_settings = client.get("/api/site-settings")
    assert public_settings.status_code == 200
    assert public_settings.headers["cache-control"] == "public, max-age=0, must-revalidate"
    assert public_settings.headers.get("etag")
    assert public_settings.json()["open_to_work_enabled"] is True
    assert public_settings.json()["open_to_work_text"] == "Open to work · Backend / AI-ML Engineer · India"
    assert public_settings.json()["hero_eyebrow"] == "Software Engineer · Backend · AI/ML"
    assert public_settings.json()["hero_title_line_1"] == "I build useful software."
    assert public_settings.json()["hero_title_line_2"] == "From dependable APIs"
    assert public_settings.json()["hero_title_line_3"] == "to intelligent applications."
    assert public_settings.json()["hero_title_line_1_color"] == "text"
    assert public_settings.json()["hero_title_line_2_color"] == "muted"
    assert public_settings.json()["hero_title_line_3_color"] == "accent"
    assert public_settings.json()["hero_proof_point"] == "Telite Systems internship · FastAPI · PostgreSQL · React · AWS EC2"
    assert set(public_settings.json()) == {
        "contact_email",
        "linkedin_url",
        "github_url",
        "open_to_work_enabled",
        "open_to_work_text",
        "hero_eyebrow",
        "hero_title_line_1",
        "hero_title_line_2",
        "hero_title_line_3",
        "hero_title_line_1_color",
        "hero_title_line_2_color",
        "hero_title_line_3_color",
        "hero_summary",
        "hero_proof_point",
        "resume_available",
    }
    assert admin_email not in public_settings.text


def test_health_endpoint_rate_limit_is_applied(client: TestClient):
    query_count = 0
    def count_queries(*_args):
        nonlocal query_count
        query_count += 1
    event.listen(engine, "before_cursor_execute", count_queries)
    try:
        responses = [client.get("/health") for _ in range(31)]
    finally:
        event.remove(engine, "before_cursor_execute", count_queries)
    assert all(response.status_code == 200 for response in responses[:30])
    assert responses[30].status_code == 429
    assert query_count == 30


def test_homepage_content_settings_use_defaults_and_preserve_omitted_fields(client):
    defaults = client.get("/api/site-settings").json()
    assert defaults["hero_summary"].startswith("I'm Kamal Kishor, a software engineer")

    headers = {"Authorization": f"Bearer {login(client)}"}
    legacy_payload = {
        "contact_email": None,
        "linkedin_url": None,
        "github_url": None,
        "open_to_work_enabled": True,
        "open_to_work_text": "Open to work · Backend / AI-ML Engineer · India",
    }
    legacy_save = client.put("/api/admin/site-settings/", headers=headers, json=legacy_payload)
    assert legacy_save.status_code == 200
    assert legacy_save.json()["hero_eyebrow"] == defaults["hero_eyebrow"]

    custom_payload = {
        **legacy_payload,
        "hero_eyebrow": "Backend · Applied AI",
        "hero_title_line_1": "Build reliable services.",
        "hero_title_line_2": "Design for failure.",
        "hero_title_line_3": "Ship useful AI.",
        "hero_title_line_1_color": "accent",
        "hero_title_line_2_color": "text",
        "hero_title_line_3_color": "muted",
        "hero_summary": "A custom homepage summary.",
        "hero_proof_point": "A custom proof point.",
    }
    custom_save = client.put("/api/admin/site-settings/", headers=headers, json=custom_payload)
    assert custom_save.status_code == 200
    assert custom_save.json()["hero_title_line_1_color"] == "accent"
    public = client.get("/api/site-settings").json()
    assert public["hero_eyebrow"] == "Backend · Applied AI"
    assert public["hero_title_line_1"] == "Build reliable services."
    assert public["hero_title_line_2_color"] == "text"
    assert public["hero_summary"] == "A custom homepage summary."
    assert public["hero_proof_point"] == "A custom proof point."

    preserved = client.put("/api/admin/site-settings/", headers=headers, json=legacy_payload)
    assert preserved.status_code == 200
    assert preserved.json()["hero_title_line_1"] == "Build reliable services."
    assert preserved.json()["hero_title_line_1_color"] == "accent"

    invalid_color = client.put(
        "/api/admin/site-settings/",
        headers=headers,
        json={**legacy_payload, "hero_title_line_1_color": "#123456"},
    )
    assert invalid_color.status_code == 422


def test_health_reports_unreachable_database_without_claiming_connected(client: TestClient):
    from app.core.database import get_db

    class BrokenDatabase:
        def execute(self, statement):
            raise RuntimeError("database unavailable")

    app.dependency_overrides[get_db] = lambda: BrokenDatabase()
    try:
        response = client.get("/health")
    finally:
        app.dependency_overrides.pop(get_db, None)
    assert response.status_code == 503
    payload = response.text
    assert '"database":"unreachable"' in payload
    assert '"checked_at":"' in payload
    assert '"status":"ok"' not in payload


def test_admin_overview_returns_aggregate_counts_and_compact_sections(client: TestClient):
    token = login(client)
    headers = {"Authorization": f"Bearer {token}"}
    old_paths = [
        "/api/admin/projects/", "/api/admin/blog-posts/", "/api/admin/resume-entries/",
        "/api/admin/contact-messages/", "/api/admin/media/", "/api/admin/seo/",
        "/api/admin/audit-logs/?limit=8",
    ]
    old_query_count = 0
    def count_old_queries(*_args):
        nonlocal old_query_count
        old_query_count += 1
    event.listen(engine, "before_cursor_execute", count_old_queries)
    try:
        old_responses = [client.get(path, headers=headers) for path in old_paths]
    finally:
        event.remove(engine, "before_cursor_execute", count_old_queries)
    assert all(response.status_code == 200 for response in old_responses)

    new_query_count = 0
    def count_new_queries(*_args):
        nonlocal new_query_count
        new_query_count += 1
    event.listen(engine, "before_cursor_execute", count_new_queries)
    try:
        response = client.get("/api/admin/overview/", headers=headers)
    finally:
        event.remove(engine, "before_cursor_execute", count_new_queries)
    assert response.status_code == 200
    assert old_query_count == 14
    assert new_query_count == 4
    payload = response.json()
    assert payload["counts"]["projects"] == 0
    assert payload["counts"]["posts"] == 0
    assert payload["recent_projects"] == []
    assert isinstance(payload["activity"], list)


def test_public_etag_revalidates_after_admin_hides_project(client: TestClient):
    token = login(client)
    headers = {"Authorization": f"Bearer {token}"}
    created = client.post(
        "/api/admin/projects/",
        headers=headers,
        json={"title": "Cache validation project", "published": True, "summary": "Cache test"},
    )
    assert created.status_code == 201
    initial = client.get("/api/projects/")
    assert initial.status_code == 200
    etag = initial.headers["etag"]
    project_id = created.json()["id"]

    edited = client.patch(f"/api/admin/projects/{project_id}", headers=headers, json={"summary": "Updated summary"})
    assert edited.status_code == 200
    edited_request = client.get("/api/projects/", headers={"If-None-Match": etag})
    assert edited_request.status_code == 200
    assert edited_request.json()[0]["summary"] == "Updated summary"

    hidden = client.patch(f"/api/admin/projects/{project_id}", headers=headers, json={"published": False})
    assert hidden.status_code == 200
    next_request = client.get("/api/projects/", headers={"If-None-Match": edited_request.headers["etag"]})
    assert next_request.status_code == 200
    assert next_request.json() == []


def test_public_blog_list_stays_summary_only_with_one_query(client: TestClient):
    with sessionmaker(bind=engine, autoflush=False, autocommit=False)() as db:
        db.add_all([
            BlogPost(title=f"Summary {index}", slug=f"summary-{index}", content="x" * 4000, published=True)
            for index in range(3)
        ])
        db.commit()
    query_count = 0
    def count_queries(*_args):
        nonlocal query_count
        query_count += 1
    event.listen(engine, "before_cursor_execute", count_queries)
    try:
        response = client.get("/api/blog-posts/")
    finally:
        event.remove(engine, "before_cursor_execute", count_queries)
    assert response.status_code == 200
    assert query_count == 1
    assert len(response.json()) == 3
    assert all("content" not in post for post in response.json())


def test_admin_project_related_post_counts_use_one_joined_query(client: TestClient):
    with sessionmaker(bind=engine, autoflush=False, autocommit=False)() as db:
        projects = [
            Project(title=f"Counted project {index}", slug=f"counted-project-{index}", published=True, sort_order=index)
            for index in range(3)
        ]
        db.add_all(projects)
        db.flush()
        db.add_all([
            BlogPost(title=f"Linked {index}", slug=f"linked-{index}", content="Small body", project_id=projects[1].id)
            for index in range(2)
        ])
        db.commit()
    token = login(client)
    query_count = 0
    def count_queries(*_args):
        nonlocal query_count
        query_count += 1
    event.listen(engine, "before_cursor_execute", count_queries)
    try:
        response = client.get("/api/admin/projects/", headers={"Authorization": f"Bearer {token}"})
    finally:
        event.remove(engine, "before_cursor_execute", count_queries)
    assert response.status_code == 200
    assert query_count == 2  # one auth lookup plus one grouped project/count query
    counts = {project["slug"]: project["related_post_count"] for project in response.json()}
    assert counts == {"counted-project-0": 0, "counted-project-1": 2, "counted-project-2": 0}


def test_blank_badge_text_falls_back_and_disabled_setting_is_preserved(client: TestClient):
    with sessionmaker(bind=engine, autoflush=False, autocommit=False)() as db:
        db.add(SiteSetting(key="open_to_work_enabled", value="false"))
        db.add(SiteSetting(key="open_to_work_text", value="   "))
        db.commit()

    settings_response = client.get("/api/site-settings")
    assert settings_response.status_code == 200
    assert settings_response.json()["open_to_work_enabled"] is False
    assert settings_response.json()["open_to_work_text"] == "Open to work · Backend / AI-ML Engineer · India"


def test_public_write_payload_limits(client: TestClient):
    too_long_contact = client.post(
        "/api/contact/",
        json={
            "name": "Visitor",
            "email": "visitor@example.com",
            "message": "x" * 5001,
        },
    )
    assert too_long_contact.status_code == 422

    too_long_path = client.post(
        "/api/analytics/event",
        json={"path": "/" + "x" * 512},
    )
    assert too_long_path.status_code == 422


def test_admin_login_refresh_and_project_crud(client: TestClient):
    email, password = create_admin()
    login_response = client.post(
        "/api/admin/auth/login",
        json={"email": email, "password": password},
    )
    assert login_response.status_code == 200
    access_token = login_response.json()["access_token"]
    headers = {"Authorization": f"Bearer {access_token}"}
    assert client.get("/api/admin/auth/me", headers=headers).json()["email"] == email

    refresh_response = client.post("/api/admin/auth/refresh")
    assert refresh_response.status_code == 200
    headers["Authorization"] = f"Bearer {refresh_response.json()['access_token']}"

    created = client.post(
        "/api/admin/projects/",
        headers=headers,
        json={
            "title": "API Smoke Project",
            "slug": "api-smoke-project",
            "summary": "Temporary integration test project",
            "tech_stack": ["FastAPI", "PostgreSQL"],
            "published": True,
        },
    )
    assert created.status_code == 201
    project_id = created.json()["id"]
    updated = client.patch(
        f"/api/admin/projects/{project_id}",
        headers=headers,
        json={"summary": "Updated integration test project"},
    )
    assert updated.status_code == 200
    assert updated.json()["summary"] == "Updated integration test project"
    assert client.get("/api/projects/").status_code == 200
    assert client.delete(f"/api/admin/projects/{project_id}", headers=headers).status_code == 204
    audit = client.get("/api/admin/audit-logs/", headers=headers)
    assert audit.status_code == 200
    project_events = [
        item for item in audit.json()
        if item["entity_type"] == "project" and item["entity_id"] == str(project_id)
    ]
    assert {item["action"] for item in project_events} == {"create", "update", "delete"}
    assert all(item["actor_email"] == email for item in project_events)
    assert len(client.get("/api/admin/audit-logs/?limit=1", headers=headers).json()) <= 1
    assert client.get("/api/admin/audit-logs/").status_code == 401

    editor_email = "audit-editor@example.com"
    with sessionmaker(bind=engine, autoflush=False, autocommit=False)() as db:
        db.add(
            User(
                email=editor_email,
                password_hash=hash_password("Editor-Smoke-Password-123!"),
                role="editor",
                is_active=True,
            )
        )
        db.commit()
    editor_login = client.post(
        "/api/admin/auth/login",
        json={"email": editor_email, "password": "Editor-Smoke-Password-123!"},
    )
    assert editor_login.status_code == 200
    editor_headers = {"Authorization": f"Bearer {editor_login.json()['access_token']}"}
    assert client.get("/api/admin/audit-logs/", headers=editor_headers).status_code == 403
    assert client.post("/api/admin/auth/logout").status_code == 200


def test_project_post_relations_cover_visibility_and_delete(client: TestClient):
    headers = {"Authorization": f"Bearer {login(client)}"}
    project_response = client.post(
        "/api/admin/projects/",
        headers=headers,
        json={"title": "Related project", "slug": "related-project", "published": True},
    )
    empty_project_response = client.post(
        "/api/admin/projects/",
        headers=headers,
        json={"title": "No posts project", "slug": "no-posts-project", "published": True},
    )
    hidden_project_response = client.post(
        "/api/admin/projects/",
        headers=headers,
        json={"title": "Hidden project", "slug": "hidden-project", "published": False},
    )
    assert project_response.status_code == empty_project_response.status_code == hidden_project_response.status_code == 201
    project_id = project_response.json()["id"]
    hidden_project_id = hidden_project_response.json()["id"]

    post_ids = {}
    for title, slug, project_ref, published in (
        ("First related post", "first-related-post", project_id, True),
        ("Second related post", "second-related-post", project_id, True),
        ("Draft related post", "draft-related-post", project_id, False),
        ("Post to hidden project", "post-to-hidden-project", hidden_project_id, True),
        ("Unlinked post", "unlinked-post", None, True),
    ):
        response = client.post(
            "/api/admin/blog-posts/",
            headers=headers,
            json={"title": title, "slug": slug, "content": "Body", "published": published, "project_id": project_ref},
        )
        assert response.status_code == 201
        post_ids[slug] = response.json()["id"]

    detail = client.get("/api/projects/related-project")
    assert detail.status_code == 200
    assert [post["slug"] for post in detail.json()["related_posts"]] == ["second-related-post", "first-related-post"]
    assert client.get("/api/projects/no-posts-project").json()["related_posts"] == []
    assert client.get("/api/projects/hidden-project").status_code == 404

    hidden_project_post = client.get("/api/blog-posts/post-to-hidden-project")
    assert hidden_project_post.status_code == 200
    assert hidden_project_post.json()["project_id"] is None
    assert hidden_project_post.json()["related_project"] is None
    assert client.get("/api/blog-posts/unlinked-post").json()["related_project"] is None

    deleted = client.delete(f"/api/admin/projects/{project_id}", headers=headers)
    assert deleted.status_code == 204
    with sessionmaker(bind=engine, autoflush=False, autocommit=False)() as db:
        surviving_posts = db.query(BlogPost).filter(BlogPost.id.in_(post_ids.values())).all()
        assert len(surviving_posts) == len(post_ids)
        assert all(post.project_id is None for post in surviving_posts if post.id in {post_ids[slug] for slug in ("first-related-post", "second-related-post", "draft-related-post")})
        assert all(post.project_id == hidden_project_id for post in surviving_posts if post.id == post_ids["post-to-hidden-project"])
        assert next(post for post in surviving_posts if post.id == post_ids["unlinked-post"]).project_id is None


def test_skill_strength_is_optional_and_publicly_visible(client: TestClient):
    headers = {"Authorization": f"Bearer {login(client)}"}
    category = client.post(
        "/api/admin/resume-entries/",
        headers=headers,
        json={"type": "skill", "title": "Backend", "description": "FastAPI"},
    )
    assert category.status_code == 201
    skills = client.get("/api/admin/skills/", headers=headers).json()
    skill = skills[0]["skills"][0]
    assert skill["level"] is None

    classified = client.patch(f"/api/admin/skills/{skill['id']}", headers=headers, json={"level": "strong"})
    assert classified.status_code == 200
    assert classified.json()["level"] == "strong"
    public_skill = client.get("/api/skills/").json()[0]["skills"][0]
    assert public_skill["level"] == "strong"

    cleared = client.patch(f"/api/admin/skills/{skill['id']}", headers=headers, json={"level": None})
    assert cleared.status_code == 200
    assert cleared.json()["level"] is None
    assert client.patch(f"/api/admin/skills/{skill['id']}", headers=headers, json={"level": "expert"}).status_code == 422
    assert client.patch(f"/api/admin/skills/{skill['id']}", json={"level": "basic"}).status_code == 401


def test_skill_reorder_moves_items_and_categories_atomically(client: TestClient):
    headers = {"Authorization": f"Bearer {login(client)}"}
    first = client.post(
        "/api/admin/resume-entries/",
        headers=headers,
        json={"type": "skill", "title": "Languages", "description": "Python · C"},
    )
    second = client.post(
        "/api/admin/resume-entries/",
        headers=headers,
        json={"type": "skill", "title": "Backend", "description": "FastAPI"},
    )
    assert first.status_code == second.status_code == 201
    first_id, second_id = first.json()["id"], second.json()["id"]
    categories = {category["id"]: category for category in client.get("/api/admin/skills/", headers=headers).json()}
    python_id, c_id = [item["id"] for item in categories[first_id]["skills"]]
    fastapi_id = categories[second_id]["skills"][0]["id"]

    reordered = client.post(
        "/api/admin/skills/reorder",
        headers=headers,
        json={
            "category_ids": [second_id, first_id],
            "categories": [
                {"category_id": second_id, "skill_ids": [fastapi_id, python_id]},
                {"category_id": first_id, "skill_ids": [c_id]},
            ],
        },
    )
    assert reordered.status_code == 204
    admin_categories = client.get("/api/admin/skills/", headers=headers).json()
    assert [category["id"] for category in sorted(admin_categories, key=lambda item: item["sort_order"])] == [second_id, first_id]
    assert [item["name"] for item in categories[first_id]["skills"]] == ["Python", "C"]
    updated_by_id = {category["id"]: category for category in admin_categories}
    assert [item["name"] for item in updated_by_id[second_id]["skills"]] == ["FastAPI", "Python"]
    assert updated_by_id[first_id]["skills"][0]["name"] == "C"
    public_categories = client.get("/api/skills/").json()
    assert [category["title"] for category in public_categories][:2] == ["Backend", "Languages"]


def test_project_blog_and_resume_orders_persist_on_public_reads(client: TestClient):
    headers = {"Authorization": f"Bearer {login(client)}"}
    project_ids = []
    for title, published in (("Order one", True), ("Order hidden", False), ("Order three", True)):
        response = client.post(
            "/api/admin/projects/",
            headers=headers,
            json={"title": title, "slug": title.lower().replace(" ", "-"), "published": published},
        )
        assert response.status_code == 201
        project_ids.append(response.json()["id"])
    before_reorder = client.get("/api/projects/")
    assert [item["title"] for item in before_reorder.json()] == ["Order one", "Order three"]
    assert client.post("/api/admin/projects/reorder", headers=headers, json={"ids": [project_ids[2], project_ids[1], project_ids[0]]}).status_code == 204
    after_reorder = client.get("/api/projects/", headers={"If-None-Match": before_reorder.headers["etag"]})
    assert after_reorder.status_code == 200
    assert [item["title"] for item in after_reorder.json()] == ["Order three", "Order one"]
    assert [item["id"] for item in client.get("/api/admin/projects/", headers=headers).json()] == [project_ids[2], project_ids[1], project_ids[0]]

    post_ids = []
    for title, published in (("Post order one", True), ("Post order hidden", False), ("Post order three", True)):
        response = client.post(
            "/api/admin/blog-posts/",
            headers=headers,
            json={"title": title, "slug": title.lower().replace(" ", "-"), "content": "Body", "published": published},
        )
        assert response.status_code == 201
        post_ids.append(response.json()["id"])
    assert client.post("/api/admin/blog-posts/reorder", headers=headers, json={"ids": [post_ids[2], post_ids[1], post_ids[0]]}).status_code == 204
    assert [item["title"] for item in client.get("/api/blog-posts/").json()] == ["Post order three", "Post order one"]
    assert [item["id"] for item in client.get("/api/admin/blog-posts/", headers=headers).json()] == [post_ids[2], post_ids[1], post_ids[0]]

    resume_ids = []
    for title in ("Timeline one", "Timeline two", "Timeline three"):
        response = client.post("/api/admin/resume-entries/", headers=headers, json={"type": "experience", "title": title})
        assert response.status_code == 201
        resume_ids.append(response.json()["id"])
    assert client.post(
        "/api/admin/resume-entries/reorder",
        headers=headers,
        json={"item_type": "experience", "ids": [resume_ids[2], resume_ids[0], resume_ids[1]]},
    ).status_code == 204
    timeline = [item["title"] for item in client.get("/api/resume/").json() if item["type"] == "experience"]
    assert timeline == ["Timeline three", "Timeline one", "Timeline two"]


def test_production_auth_cookie_and_origin_protection(client: TestClient, monkeypatch):
    monkeypatch.setattr(settings, "environment", "production")
    email, password = create_admin()
    allowed_origin = settings.cors_origin_list[0]

    login_response = client.post(
        "/api/admin/auth/login",
        headers={"Origin": allowed_origin},
        json={"email": email, "password": password},
    )
    assert login_response.status_code == 200
    refresh_cookie = login_response.headers["set-cookie"].lower()
    assert "httponly" in refresh_cookie
    assert "secure" in refresh_cookie
    assert "samesite=none" in refresh_cookie

    assert client.post(
        "/api/admin/auth/login",
        headers={"Origin": "https://attacker.example"},
        json={"email": email, "password": password},
    ).status_code == 403
    assert client.post("/api/admin/auth/refresh").status_code == 403
    assert client.post(
        "/api/admin/auth/refresh",
        headers={"Origin": "https://attacker.example"},
    ).status_code == 403
    assert client.post(
        "/api/admin/auth/logout",
        headers={"Origin": "https://attacker.example"},
    ).status_code == 403


def test_refresh_token_can_only_be_rotated_once_concurrently(client: TestClient):
    email, _ = create_admin()
    with sessionmaker(bind=engine, autoflush=False, autocommit=False)() as db:
        user = db.query(User).filter(User.email == email).one()
        _, raw_refresh_token = issue_token_pair(db, user)

    barrier = Barrier(2)

    def rotate():
        with sessionmaker(bind=engine, autoflush=False, autocommit=False)() as db:
            barrier.wait(timeout=5)
            try:
                rotate_refresh_token(db, raw_refresh_token)
                return "rotated"
            except HTTPException as error:
                return error.status_code

    with ThreadPoolExecutor(max_workers=2) as executor:
        results = list(executor.map(lambda _: rotate(), range(2)))

    assert results.count("rotated") == 1
    assert results.count(401) == 1


def test_blog_summary_tags_reading_time_and_publish_date(client: TestClient):
    headers = {"Authorization": f"Bearer {login(client)}"}
    body = '---\ntags: ["Backend", "Reliability"]\n---\n\n# Example title\n\nA readable opening paragraph with useful context.\n\n## Details\nMore text.'
    created = client.post(
        "/api/admin/blog-posts/",
        headers=headers,
        json={"title": "Example title", "content": body},
    )
    assert created.status_code == 201
    post = created.json()
    assert post["summary"] is None
    assert post["published_at"] is None

    published = client.patch(
        f"/api/admin/blog-posts/{post['id']}", headers=headers, json={"published": True}
    ).json()
    assert published["published_at"] is not None
    item = next(row for row in client.get("/api/blog-posts/").json() if row["slug"] == post["slug"])
    assert item["summary"] == "A readable opening paragraph with useful context."
    assert item["tags"] == ["Backend", "Reliability"]
    assert item["reading_time_minutes"] == 1
    assert "content" not in item

    updated = client.patch(
        f"/api/admin/blog-posts/{post['id']}", headers=headers, json={"summary": "A chosen excerpt."}
    )
    assert updated.json()["summary"] == "A chosen excerpt."
    item = next(row for row in client.get("/api/blog-posts/").json() if row["slug"] == post["slug"])
    assert item["summary"] == "A chosen excerpt."
    assert "content" not in item

    empty_metadata = client.post(
        "/api/admin/blog-posts/",
        headers=headers,
        json={"title": "No metadata", "content": "# No metadata\n\nFirst paragraph without a cover, summary, or tags."},
    ).json()
    client.patch(f"/api/admin/blog-posts/{empty_metadata['id']}", headers=headers, json={"published": True})
    item = next(row for row in client.get("/api/blog-posts/").json() if row["slug"] == empty_metadata["slug"])
    assert item["summary"] == "First paragraph without a cover, summary, or tags."
    assert item["tags"] == []
    assert item["cover_image_url"] is None
    assert "content" not in item


def test_admin_blog_resume_and_seo_crud_are_audited(client: TestClient):
    headers = {"Authorization": f"Bearer {login(client)}"}

    blog = client.post(
        "/api/admin/blog-posts/",
        headers=headers,
        json={"title": "Audit Trail Test", "content": "Draft body"},
    )
    assert blog.status_code == 201
    blog_id = blog.json()["id"]
    assert client.patch(
        f"/api/admin/blog-posts/{blog_id}", headers=headers, json={"published": True}
    ).status_code == 200
    assert client.delete(f"/api/admin/blog-posts/{blog_id}", headers=headers).status_code == 204

    resume = client.post(
        "/api/admin/resume-entries/",
        headers=headers,
        json={"type": "experience", "title": "Audit Test Role"},
    )
    assert resume.status_code == 201
    resume_id = resume.json()["id"]
    assert client.patch(
        f"/api/admin/resume-entries/{resume_id}", headers=headers, json={"title": "Updated Role"}
    ).status_code == 200
    assert client.delete(f"/api/admin/resume-entries/{resume_id}", headers=headers).status_code == 204

    seo = client.post(
        "/api/admin/seo/",
        headers=headers,
        json={"entity_type": "site", "title": "Audit Test Site"},
    )
    assert seo.status_code == 201
    seo_id = seo.json()["id"]
    assert client.patch(
        f"/api/admin/seo/{seo_id}", headers=headers, json={"title": "Updated Site Title"}
    ).status_code == 200
    assert client.delete(f"/api/admin/seo/{seo_id}", headers=headers).status_code == 204

    events = client.get("/api/admin/audit-logs/?limit=100", headers=headers).json()
    assert {event["entity_type"] for event in events} >= {"blog_post", "resume_entry", "seo_meta"}


def test_contact_submission_and_admin_message_review(client: TestClient, monkeypatch, caplog):
    from app.routers.public import contact as contact_router
    from app.services.contact_notifications import send_contact_notification

    notifications = []

    def local_notification(*args):
        notifications.append(args)
        send_contact_notification(*args)

    monkeypatch.setattr(
        contact_router,
        "send_contact_notification",
        local_notification,
    )
    honeytrap = client.post(
        "/api/contact/",
        json={
            "name": "Automated Visitor",
            "email": "bot@example.com",
            "message": "This message should not be stored.",
            "website": "https://spam.example",
        },
    )
    assert honeytrap.status_code == 200
    assert honeytrap.json()["status"] == "received"
    assert honeytrap.json()["id"] is None
    assert notifications == []
    with sessionmaker(bind=engine, autoflush=False, autocommit=False)() as db:
        assert db.query(ContactMessage).count() == 0

    message = client.post(
        "/api/contact/",
        json={
            "name": "API Smoke Test",
            "email": "smoke-contact@example.com",
            "message": "Temporary integration test message",
        },
    )
    assert message.status_code == 200
    message_id = message.json()["id"]
    assert notifications == [("API Smoke Test", "smoke-contact@example.com", "Temporary integration test message")]
    assert "Contact notification skipped because Resend is not fully configured" in caplog.text

    headers = {"Authorization": f"Bearer {login(client)}"}
    messages = client.get("/api/admin/contact-messages/", headers=headers)
    assert messages.status_code == 200
    assert any(item["id"] == message_id for item in messages.json())

    reviewed = client.patch(f"/api/admin/contact-messages/{message_id}/read", headers=headers)
    assert reviewed.status_code == 200
    assert reviewed.json()["is_read"] is True
    assert client.delete(f"/api/admin/contact-messages/{message_id}", headers=headers).status_code == 204


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"name": "A", "email": "visitor@example.com", "message": "A long enough message"},
        {"name": "Visitor", "email": "not-an-email", "message": "A long enough message"},
        {"name": "Visitor", "email": "visitor@example.com", "message": "short"},
        {"name": "Visitor", "email": "visitor@example.com", "message": "x" * 2001},
        {"name": "  ", "email": "visitor@example.com", "message": "A long enough message"},
        {"name": "Visitor", "email": "visitor@example.com", "message": "          "},
        {"name": "Visitor", "email": "   ", "message": "A long enough message"},
    ],
)
def test_contact_rejects_invalid_values(client: TestClient, payload):
    assert client.post("/api/contact/", json=payload).status_code == 422


def test_invalid_resend_response_does_not_lose_contact_message(client: TestClient, monkeypatch, caplog):
    from app.routers.public import contact as contact_router
    from app.services import contact_notifications

    monkeypatch.setattr(settings, "resend_api_key", SecretStr("re_test_invalid_key"))
    monkeypatch.setattr(settings, "resend_from_email", "Portfolio <portfolio@example.test>")
    monkeypatch.setattr(settings, "contact_notification_to", "owner@example.test")
    monkeypatch.setattr(contact_router, "send_contact_notification", contact_notifications.send_contact_notification)

    class InvalidKeyResponse:
        def raise_for_status(self):
            raise RuntimeError("fake Resend rejection")

    monkeypatch.setattr(contact_notifications.httpx, "post", lambda *args, **kwargs: InvalidKeyResponse())
    response = client.post(
        "/api/contact/",
        json={"name": "Local Test", "email": "visitor@example.com", "message": "A valid local test message"},
    )
    assert response.status_code == 200
    assert response.json()["status"] == "received"
    assert "Resend contact notification failed" in caplog.text
    with sessionmaker(bind=engine, autoflush=False, autocommit=False)() as db:
        assert db.query(ContactMessage).filter(ContactMessage.id == response.json()["id"]).count() == 1


def test_contact_notification_skips_when_unconfigured_and_sanitizes_subject(monkeypatch, caplog):
    from app.services import contact_notifications

    monkeypatch.setattr(settings, "contact_notification_dry_run", False)
    calls = []
    monkeypatch.setattr(contact_notifications.httpx, "post", lambda *args, **kwargs: calls.append(args))
    contact_notifications.send_contact_notification("Local", "visitor@example.com", "A message")
    assert calls == []
    assert "skipped because Resend is not fully configured" in caplog.text

    captured = {}
    monkeypatch.setattr(settings, "resend_api_key", SecretStr("re_local_test_only"))
    monkeypatch.setattr(settings, "resend_from_email", "Portfolio <portfolio@example.test>")
    monkeypatch.setattr(settings, "contact_notification_to", "owner@example.test")

    class AcceptedResponse:
        def raise_for_status(self):
            return None

    monkeypatch.setattr(
        contact_notifications.httpx,
        "post",
        lambda endpoint, **kwargs: (captured.update(endpoint=endpoint, **kwargs) or AcceptedResponse()),
    )
    contact_notifications.send_contact_notification("Kamal\r\nBcc: injected@example.com", "visitor@example.com", "A message")
    email_payload = captured["json"]
    assert "\r" not in email_payload["subject"] and "\n" not in email_payload["subject"]
    assert email_payload["reply_to"] == "visitor@example.com"
    assert email_payload["to"] == ["owner@example.test"]


def test_contact_notification_dry_run_never_sends(monkeypatch, caplog):
    from app.services import contact_notifications

    calls = []
    monkeypatch.setattr(settings, "contact_notification_dry_run", True)
    monkeypatch.setattr(contact_notifications.httpx, "post", lambda *args, **kwargs: calls.append(args))
    contact_notifications.send_contact_notification("Local", "visitor@example.com", "A message")

    assert calls == []
    assert "attempted in dry-run mode; no email was sent" in caplog.text


def test_production_startup_logs_missing_resend_key_at_debug(monkeypatch, caplog):
    import logging

    from app.main import warn_about_missing_production_email_configuration

    caplog.set_level(logging.DEBUG, logger="portfolio.http")
    monkeypatch.setattr(settings, "environment", "production")
    monkeypatch.setattr(settings, "resend_api_key", SecretStr(""))
    warn_about_missing_production_email_configuration()

    assert "RESEND_API_KEY is missing in production" in caplog.text
    assert any(
        record.levelno == logging.DEBUG and "RESEND_API_KEY is missing in production" in record.message
        for record in caplog.records
    )


def test_admin_site_settings_and_resume_media_delete_safety(client: TestClient, monkeypatch):
    headers = {"Authorization": f"Bearer {login(client)}"}
    media = Media(
        filename="Kamal_Kishor_Resume.pdf",
        url="neon-storage://uploads/portfolio/resume.pdf",
        storage_key="portfolio/resume.pdf",
        content_type="application/pdf",
    )
    with sessionmaker(bind=engine, autoflush=False, autocommit=False)() as db:
        db.add(media)
        db.commit()
        db.refresh(media)
        media_id = media.id

    update = client.put(
        "/api/admin/site-settings/",
        headers=headers,
        json={
            "contact_email": "kamalpandey12345coc@gmail.com",
            "linkedin_url": "https://linkedin.com/in/kamal-kishor",
            "github_url": "https://github.com/Kamal-kishor1",
            "open_to_work_enabled": True,
            "open_to_work_text": "Open to work · Backend / AI-ML Engineer · India",
            "resume_pdf_media_id": media_id,
        },
    )
    assert update.status_code == 200
    assert update.json()["resume_available"] is True
    assert client.get("/api/site-settings").json()["contact_email"] == "kamalpandey12345coc@gmail.com"

    signed_urls = []
    from io import BytesIO
    monkeypatch.setattr("app.routers.public.resume.stream_object", lambda key: {"Body": BytesIO(b"%PDF-test"), "ContentLength": 9, "ETag": '"pdf-etag"'})
    monkeypatch.setattr("app.routers.public.resume.head_object", lambda key: {"ContentLength": 9, "ETag": '"pdf-etag"'})

    def fake_presigned_download_url(key: str, filename: str | None = None, inline: bool = False) -> str:
        signed_urls.append((key, filename, inline))
        return "https://storage.example/signed-resume"

    monkeypatch.setattr("app.routers.public.resume.presigned_download_url", fake_presigned_download_url)
    download = client.get("/api/resume/download", follow_redirects=False)
    assert download.status_code == 302
    assert download.headers["location"] == "https://storage.example/signed-resume"
    assert signed_urls == [("portfolio/resume.pdf", "Kamal_Kishor_Resume.pdf", False)]
    preview = client.get("/api/resume/preview", headers={"Origin": "http://localhost:3001"})
    assert preview.status_code == 200
    assert preview.content == b"%PDF-test"
    assert preview.headers["content-type"] == "application/pdf"
    assert preview.headers["content-disposition"].startswith("inline;")
    assert preview.headers["etag"] == '"pdf-etag"'
    assert "X-Frame-Options" not in preview.headers
    assert "http://localhost:3001" in preview.headers["content-security-policy"]
    assert preview.headers["access-control-allow-origin"] == "http://localhost:3001"
    assert client.get("/health").headers["x-frame-options"] == "DENY"
    preview_head = client.head("/api/resume/preview", headers={"Origin": "http://localhost:3001"})
    assert preview_head.status_code == 200
    assert preview_head.headers["content-type"] == "application/pdf"
    assert preview_head.headers["content-disposition"].startswith("inline;")
    assert preview_head.headers["etag"] == '"pdf-etag"'
    assert preview_head.headers["cache-control"] == "private, no-store"
    assert "X-Frame-Options" not in preview_head.headers
    assert "frame-ancestors 'self' http://localhost:3001" in preview_head.headers["content-security-policy"]
    assert preview_head.headers["access-control-allow-origin"] == "http://localhost:3001"

    from botocore.exceptions import ClientError
    monkeypatch.setattr("app.routers.public.resume.stream_object", lambda key: (_ for _ in ()).throw(ClientError({"Error": {"Code": "NoSuchKey"}}, "GetObject")))
    assert client.get("/api/resume/preview").status_code == 404
    monkeypatch.setattr("app.routers.public.resume.stream_object", lambda key: (_ for _ in ()).throw(RuntimeError("storage down")))
    assert client.get("/api/resume/preview").status_code == 503

    assert client.delete(f"/api/admin/media/{media_id}", headers=headers).status_code == 204
    assert client.get("/api/site-settings").json()["resume_available"] is False
    assert client.get("/api/resume/download").status_code == 404
    assert client.get("/api/resume/preview").status_code == 404


def test_resume_pdf_upload_select_download_clear_delete_and_validation(client: TestClient, monkeypatch):
    from urllib.parse import urlencode

    from app.routers.admin import media as media_router
    from app.services import object_storage

    monkeypatch.setattr(settings, "aws_access_key_id", SecretStr("local-test-access"))
    monkeypatch.setattr(settings, "aws_secret_access_key", SecretStr("local-test-secret"))
    monkeypatch.setattr(settings, "aws_endpoint_url_s3", "https://storage.local.test")
    monkeypatch.setattr(settings, "aws_region", "us-test-1")
    stored_objects = []
    monkeypatch.setattr(
        media_router,
        "upload_object",
        lambda key, body, content_type: stored_objects.append((key, body, content_type)),
    )

    signed_parameters = []

    class LocalObjectStorage:
        def generate_presigned_url(self, operation, Params, ExpiresIn):
            signed_parameters.append((operation, Params, ExpiresIn))
            response_disposition = Params.get("ResponseContentDisposition", "")
            query = urlencode({"response-content-disposition": response_disposition})
            return f"https://storage.local.test/signed?{query}"

        def delete_object(self, **kwargs):
            return None

    monkeypatch.setattr(object_storage, "_client", lambda endpoint_url=None: LocalObjectStorage())
    headers = {"Authorization": f"Bearer {login(client)}"}
    pdf_body = b"%PDF-1.7\nlocal fake PDF\n%%EOF"
    upload = client.post(
        "/api/admin/media/upload",
        headers=headers,
        files={"file": ("Kamal_Kishor_Resume.pdf", pdf_body, "application/pdf")},
        data={"alt_text": "Résumé document"},
    )
    assert upload.status_code == 201
    pdf_id = upload.json()["id"]
    assert stored_objects[0][1:] == (pdf_body, "application/pdf")

    non_pdf = client.post(
        "/api/admin/media/",
        headers=headers,
        json={"filename": "not-resume.txt", "url": "https://files.local.test/not-resume.txt", "alt_text": "Not a résumé"},
    )
    assert non_pdf.status_code == 201

    settings_payload = {
        "contact_email": "kamalpandey12345coc@gmail.com",
        "linkedin_url": "https://linkedin.com/in/kamal-kishor",
        "github_url": "https://github.com/Kamal-kishor1",
        "open_to_work_enabled": True,
        "open_to_work_text": "Open to work · Backend / AI-ML Engineer · India",
    }
    invalid_email = client.put(
        "/api/admin/site-settings/",
        headers=headers,
        json={**settings_payload, "contact_email": "bad-email", "resume_pdf_media_id": pdf_id},
    )
    assert invalid_email.status_code == 422
    invalid_url = client.put(
        "/api/admin/site-settings/",
        headers=headers,
        json={**settings_payload, "linkedin_url": "not a URL", "resume_pdf_media_id": pdf_id},
    )
    assert invalid_url.status_code == 422
    invalid_pdf = client.put(
        "/api/admin/site-settings/",
        headers=headers,
        json={**settings_payload, "resume_pdf_media_id": non_pdf.json()["id"]},
    )
    assert invalid_pdf.status_code == 422

    selected = client.put(
        "/api/admin/site-settings/",
        headers=headers,
        json={**settings_payload, "resume_pdf_media_id": pdf_id},
    )
    assert selected.status_code == 200
    assert selected.json()["resume_available"] is True

    public_settings = client.get("/api/site-settings")
    assert public_settings.status_code == 200
    assert set(public_settings.json()) == {
        "contact_email",
        "linkedin_url",
        "github_url",
        "open_to_work_enabled",
        "open_to_work_text",
        "hero_eyebrow",
        "hero_title_line_1",
        "hero_title_line_2",
        "hero_title_line_3",
        "hero_title_line_1_color",
        "hero_title_line_2_color",
        "hero_title_line_3_color",
        "hero_summary",
        "hero_proof_point",
        "resume_available",
    }
    assert "smoke-admin@example.com" not in public_settings.text

    download = client.get("/api/resume/download", follow_redirects=False)
    assert download.status_code == 302
    assert "response-content-disposition=" in download.headers["location"]
    assert "Kamal_Kishor_Resume.pdf" in download.headers["location"]
    assert signed_parameters[-1][0] == "get_object"
    assert signed_parameters[-1][1]["ResponseContentDisposition"] == 'attachment; filename="Kamal_Kishor_Resume.pdf"'
    from io import BytesIO
    monkeypatch.setattr("app.routers.public.resume.stream_object", lambda key: {"Body": BytesIO(pdf_body), "ContentLength": len(pdf_body)})
    monkeypatch.setattr("app.routers.public.resume.head_object", lambda key: {"ContentLength": len(pdf_body)})
    preview = client.get("/api/resume/preview", follow_redirects=False)
    assert preview.status_code == 200
    assert preview.content == pdf_body
    assert preview.headers["content-type"] == "application/pdf"
    assert preview.headers["content-disposition"].startswith("inline;")
    assert signed_parameters[-1][1]["ResponseContentDisposition"] == 'attachment; filename="Kamal_Kishor_Resume.pdf"'

    cleared = client.put(
        "/api/admin/site-settings/",
        headers=headers,
        json={**settings_payload, "resume_pdf_media_id": None},
    )
    assert cleared.status_code == 200
    assert cleared.json()["resume_available"] is False
    unavailable = client.get("/api/resume/download")
    assert unavailable.status_code == 404
    assert unavailable.json() == {"detail": "Résumé PDF is not available"}

    reselected = client.put(
        "/api/admin/site-settings/",
        headers=headers,
        json={**settings_payload, "resume_pdf_media_id": pdf_id},
    )
    assert reselected.status_code == 200
    assert client.delete(f"/api/admin/media/{pdf_id}", headers=headers).status_code == 204
    with sessionmaker(bind=engine, autoflush=False, autocommit=False)() as db:
        resume_setting = db.query(SiteSetting).filter(SiteSetting.key == "resume_pdf").one()
        assert resume_setting.media_id is None
    assert client.get("/api/site-settings").json()["resume_available"] is False
    assert client.get("/api/resume/download").status_code == 404


def test_contact_write_rate_limit(client: TestClient):
    statuses = [
        client.post(
            "/api/contact/",
            json={
                "name": "Rate Limit Test",
                "email": "rate-limit@example.com",
                "message": f"Rate limit test message {index}",
            },
        ).status_code
        for index in range(21)
    ]
    assert statuses[:20] == [200] * 20
    assert statuses[20] == 429


def test_media_upload_validation_and_storage(client: TestClient, monkeypatch):
    from app.routers.admin import media as media_router

    monkeypatch.setattr(settings, "aws_access_key_id", SecretStr("test-access"))
    monkeypatch.setattr(settings, "aws_secret_access_key", SecretStr("test-secret"))
    monkeypatch.setattr(settings, "aws_endpoint_url_s3", "https://storage.example.test")
    monkeypatch.setattr(settings, "aws_region", "aws-us-east-1")
    uploaded = {}
    monkeypatch.setattr(
        media_router,
        "upload_object",
        lambda key, body, content_type: uploaded.update(
            key=key, body=body, content_type=content_type
        ),
    )
    monkeypatch.setattr(media_router, "presigned_download_url", lambda key: f"https://signed.test/{key}")
    token = login(client)
    headers = {"Authorization": f"Bearer {token}"}

    response = client.post(
        "/api/admin/media/upload",
        headers=headers,
        files={"file": ("avatar.png", b"\x89PNG\r\n\x1a\nimage", "image/png")},
        data={"alt_text": "Profile image"},
    )
    assert response.status_code == 201
    assert response.json()["filename"] == "avatar.png"
    assert response.json()["url"].startswith("https://signed.test/portfolio/")
    assert response.json()["content_type"] == "image/png"
    assert uploaded["body"] == b"\x89PNG\r\n\x1a\nimage"

    rejected = client.post(
        "/api/admin/media/upload",
        headers=headers,
        files={"file": ("fake.png", b"not an image", "image/png")},
        data={"alt_text": "Invalid image"},
    )
    assert rejected.status_code == 415

    monkeypatch.setattr(settings, "max_upload_size_bytes", 8)
    oversized = client.post(
        "/api/admin/media/upload",
        headers=headers,
        files={"file": ("large.png", b"\x89PNG\r\n\x1a\nX", "image/png")},
        data={"alt_text": "Large image"},
    )
    assert oversized.status_code == 413

    monkeypatch.setattr(
        media_router,
        "upload_object",
        lambda key, body, content_type: (_ for _ in ()).throw(RuntimeError("storage unavailable")),
    )
    storage_failure = client.post(
        "/api/admin/media/upload",
        headers=headers,
        files={"file": ("valid.png", b"\x89PNG\r\n\x1a\n", "image/png")},
        data={"alt_text": "Valid image"},
    )
    assert storage_failure.status_code == 502


def test_new_registered_media_requires_nonempty_alt_text(client: TestClient):
    headers = {"Authorization": f"Bearer {login(client)}"}
    endpoint = "/api/admin/media/"
    assert client.post(endpoint, headers=headers, json={"filename": "image.png", "url": "https://cdn.test/image.png"}).status_code == 422
    assert client.post(endpoint, headers=headers, json={"filename": "image.png", "url": "https://cdn.test/image.png", "alt_text": "   "}).status_code == 422
    created = client.post(endpoint, headers=headers, json={"filename": "image.png", "url": "https://cdn.test/image.png", "alt_text": "Portfolio portrait"})
    assert created.status_code == 201
    assert created.json()["alt_text"] == "Portfolio portrait"


def test_media_in_use_cannot_be_deleted(client: TestClient):
    session_factory = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    with session_factory() as db:
        media = Media(filename="cover.png", url="https://example.com/cover.png")
        db.add(media)
        db.flush()
        db.add(
            Project(
                title="Media Reference Test",
                slug="media-reference-test",
                tech_stack=[],
                published=False,
                cover_image_id=media.id,
            )
        )
        db.commit()
        media_id = media.id

    response = client.delete(
        f"/api/admin/media/{media_id}",
        headers={"Authorization": f"Bearer {login(client)}"},
    )
    assert response.status_code == 409
    assert response.json()["detail"].startswith("Media is used")
