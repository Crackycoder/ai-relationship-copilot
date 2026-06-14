from app.services.ai import local_style_profile


def test_local_style_profile_is_stable():
    profile = local_style_profile(["hey what's up", "yeah sounds good", "hey see you soon"])
    assert profile["average_message_words"] > 0
    assert "hey" in profile["common_phrases"]
    assert profile["capitalization"] == "mostly lowercase"

