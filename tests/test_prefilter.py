"""Tests for prefilter module."""

from __future__ import annotations

from ai_shorttv.prefilter import RULE_KEYWORDS, prefilter_scene


class TestPrefilterScene:
    """Test rule-based scene pre-filtering."""

    def test_clean_scene_returns_false(self) -> None:
        content = "今天天气真好，我们一起去公园散步吧。"
        assert prefilter_scene(content) is False

    def test_scene_with_violence_keyword_returns_true(self) -> None:
        content = "他拿刀砍向了对方。"
        assert prefilter_scene(content) is True

    def test_scene_with_superstition_keyword_returns_true(self) -> None:
        content = "老人说这房子风水不好。"
        assert prefilter_scene(content) is True

    def test_scene_with_values_keyword_returns_true(self) -> None:
        content = "他开着跑车炫富。"
        assert prefilter_scene(content) is True

    def test_scene_with_pornography_keyword_returns_true(self) -> None:
        content = "他们在一个赌局中下注。"
        assert prefilter_scene(content) is True

    def test_scene_with_history_keyword_returns_true(self) -> None:
        content = "秦始皇统一了六国。"
        assert prefilter_scene(content) is True

    def test_scene_with_redline_keyword_returns_true(self) -> None:
        content = "他因为诈骗被抓了。"
        assert prefilter_scene(content) is True

    def test_scene_with_minor_keyword_returns_true(self) -> None:
        content = "这个未成年的孩子很可怜。"
        assert prefilter_scene(content) is True

    def test_scene_with_payment_keyword_returns_true(self) -> None:
        content = "只要充值VIP就能解锁。"
        assert prefilter_scene(content) is True

    def test_enabled_rules_only(self) -> None:
        content = "他拿刀砍向了对方。"
        only_minor = [{"id": "minor"}]
        assert prefilter_scene(content, enabled_rules=only_minor) is False

    def test_enabled_rules_match(self) -> None:
        content = "这个未成年的孩子很可怜。"
        only_minor = [{"id": "minor"}]
        assert prefilter_scene(content, enabled_rules=only_minor) is True

    def test_empty_scene_returns_false(self) -> None:
        assert prefilter_scene("") is False

    def test_whitespace_only_scene_returns_false(self) -> None:
        assert prefilter_scene("   \n  ") is False

    def test_partial_keyword_match(self) -> None:
        assert prefilter_scene("杀手来了") is True

    def test_keyword_in_dialogue(self) -> None:
        content = '他说："你这个人真是拜金。"'
        assert prefilter_scene(content) is True

    def test_no_rules_enabled(self) -> None:
        content = "他拿刀砍向了对方。"
        assert prefilter_scene(content, enabled_rules=[]) is False

    def test_unknown_rule_id_ignored(self) -> None:
        content = "他拿刀砍向了对方。"
        unknown_rules = [{"id": "nonexistent"}]
        assert prefilter_scene(content, enabled_rules=unknown_rules) is False


class TestRuleKeywords:
    """Test keyword dictionary completeness."""

    def test_all_default_rules_have_keywords(self) -> None:
        from ai_shorttv.prompts import DEFAULT_RULES

        for rule in DEFAULT_RULES:
            assert rule["id"] in RULE_KEYWORDS, (
                f"Rule '{rule['id']}' missing from RULE_KEYWORDS"
            )

    def test_keyword_lists_not_empty(self) -> None:
        for rule_id, keywords in RULE_KEYWORDS.items():
            assert len(keywords) > 0, (
                f"Rule '{rule_id}' has empty keyword list"
            )
