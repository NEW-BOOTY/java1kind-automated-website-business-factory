"""
Copyright © Devin B. Royal. All Rights Reserved.

Tests for J1K-WBF-005 — Automated Website Business Factory
"""
import sys
import os
import json

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src", "core"))

from website_factory import (
    WebsiteGenerator,
    BusinessInfo,
    SEOEngine,
    BrandingEngine,
    PageBuilder,
    INDUSTRY_TEMPLATES,
)

import pytest


@pytest.fixture
def gen():
    return WebsiteGenerator()


@pytest.fixture
def restaurant_info():
    return BusinessInfo(
        business_name="Luigi's Ristorante",
        industry_id="restaurant",
        tagline="Authentic Italian Cuisine",
        phone="555-123-4567",
        email="info@luigis.com",
        address="123 Main St",
        city="Boston",
        state="MA",
        zip_code="02101",
        description="Family-owned Italian restaurant serving since 1985.",
        keywords=["italian restaurant", "boston", "pasta", "pizza"],
    )


# ---------------------------------------------------------------------------
# Industry templates
# ---------------------------------------------------------------------------

def test_15_industry_templates():
    assert len(INDUSTRY_TEMPLATES) == 15


def test_all_templates_have_required_fields():
    for t in INDUSTRY_TEMPLATES:
        assert "id" in t
        assert "name" in t
        assert "color" in t
        assert "accent" in t


def test_list_industries(gen):
    industries = gen.list_industries()
    assert len(industries) == 15
    ids = [i["id"] for i in industries]
    assert "restaurant" in ids
    assert "tech_startup" in ids
    assert "law_firm" in ids


def test_get_template(gen):
    t = gen.get_template("dental")
    assert t is not None
    assert t["name"] == "Dental & Medical Practice"


def test_get_unknown_template(gen):
    assert gen.get_template("underwater_basket_weaving") is None


# ---------------------------------------------------------------------------
# Website generation
# ---------------------------------------------------------------------------

def test_generate_website(gen, restaurant_info):
    site = gen.generate(restaurant_info)
    assert site.business_name == "Luigi's Ristorante"
    assert site.industry_id == "restaurant"
    assert len(site.pages) == 4


def test_generated_pages_have_ids(gen, restaurant_info):
    site = gen.generate(restaurant_info)
    page_ids = [p.page_id for p in site.pages]
    assert "home" in page_ids
    assert "about" in page_ids
    assert "services" in page_ids
    assert "contact" in page_ids


def test_home_page_contains_business_name(gen, restaurant_info):
    site = gen.generate(restaurant_info)
    home = next(p for p in site.pages if p.page_id == "home")
    assert "Luigi's Ristorante" in home.content


def test_contact_page_contains_phone(gen, restaurant_info):
    site = gen.generate(restaurant_info)
    contact = next(p for p in site.pages if p.page_id == "contact")
    assert "555-123-4567" in contact.content


def test_generate_unknown_industry(gen):
    info = BusinessInfo(business_name="X", industry_id="nonexistent")
    with pytest.raises(ValueError, match="Unknown industry"):
        gen.generate(info)


def test_pages_have_meta_description(gen, restaurant_info):
    site = gen.generate(restaurant_info)
    for page in site.pages:
        assert page.meta_description, f"Page {page.page_id} missing meta description"


# ---------------------------------------------------------------------------
# SEO Engine
# ---------------------------------------------------------------------------

def test_seo_meta_tags(restaurant_info):
    seo = SEOEngine()
    tags = seo.generate_meta_tags(restaurant_info, "Home")
    assert "Luigi's Ristorante" in tags["title"]
    assert len(tags["title"]) <= 60
    assert len(tags["description"]) <= 160
    assert "og:title" in tags


def test_seo_title_truncation():
    seo = SEOEngine()
    info = BusinessInfo(
        business_name="A" * 50,
        industry_id="restaurant",
        description="x" * 200,
    )
    tags = seo.generate_meta_tags(info, "Very Long Page Title Name Here")
    assert len(tags["title"]) <= 60
    assert len(tags["description"]) <= 160


def test_seo_local_schema(restaurant_info):
    seo = SEOEngine()
    schema = seo.generate_local_schema(restaurant_info)
    assert schema["@type"] == "LocalBusiness"
    assert schema["name"] == "Luigi's Ristorante"
    assert schema["telephone"] == "555-123-4567"
    assert schema["address"]["addressLocality"] == "Boston"


def test_seo_audit_no_issues(gen, restaurant_info):
    site = gen.generate(restaurant_info)
    seo = SEOEngine()
    report = seo.audit_seo(site.pages)
    assert report["score"] > 0
    assert report["pages_audited"] == 4


def test_seo_audit_detects_missing_description():
    from website_factory import WebsitePage
    seo = SEOEngine()
    pages = [WebsitePage(page_id="bare", title="Bare", slug="bare", content="<p>x</p>")]
    report = seo.audit_seo(pages)
    assert any("missing meta description" in i for i in report["issues"])


# ---------------------------------------------------------------------------
# Branding Engine
# ---------------------------------------------------------------------------

def test_branding_css_contains_color(restaurant_info):
    branding = BrandingEngine()
    template = next(t for t in INDUSTRY_TEMPLATES if t["id"] == "restaurant")
    css = branding.generate_css(restaurant_info, template)
    assert template["color"] in css
    assert template["accent"] in css


def test_branding_svg_logo():
    branding = BrandingEngine()
    svg = branding.generate_svg_logo("Alpha Beta", "#c0392b")
    assert "<svg" in svg
    assert "AB" in svg
    assert "#c0392b" in svg


# ---------------------------------------------------------------------------
# Export to directory
# ---------------------------------------------------------------------------

def test_export_to_directory(gen, restaurant_info, tmp_path):
    site = gen.generate(restaurant_info)
    created = gen.export_to_directory(site, str(tmp_path), restaurant_info)
    assert len(created) > 0
    assert (tmp_path / "index.html").exists()
    assert (tmp_path / "style.css").exists()
    assert (tmp_path / "logo.svg").exists()
    assert (tmp_path / "schema.json").exists()


def test_schema_json_valid(gen, restaurant_info, tmp_path):
    site = gen.generate(restaurant_info)
    gen.export_to_directory(site, str(tmp_path), restaurant_info)
    schema = json.loads((tmp_path / "schema.json").read_text())
    assert schema["@type"] == "LocalBusiness"


def test_client_delivery_package(gen, restaurant_info, tmp_path):
    pkg_dir = gen.build_client_delivery_package(restaurant_info, str(tmp_path))
    assert (tmp_path / "DELIVERY_README.md").exists()
    assert (tmp_path / "website" / "index.html").exists()


def test_all_15_industries_generate(gen):
    for template in INDUSTRY_TEMPLATES:
        info = BusinessInfo(
            business_name=f"Test {template['name']}",
            industry_id=template["id"],
            description="A local business.",
        )
        site = gen.generate(info)
        assert len(site.pages) == 4


# Copyright © Devin B. Royal. All Rights Reserved.
