import httpx

from app.main import app


async def test_chat_ui_is_served():
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/ui")
        alias_response = await client.get("/chat.html")

    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
    body = response.text
    assert "تأمينك الذكي" in body
    assert "/chat/" in body
    assert "http://localhost:8000" in body
    assert alias_response.status_code == 200
    assert "text/html" in alias_response.headers["content-type"]
