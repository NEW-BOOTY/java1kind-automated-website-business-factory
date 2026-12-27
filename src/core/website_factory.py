"""
Copyright © Devin B. Royal. All Rights Reserved.

J1K-WBF-005 — Automated Website Business Factory
Core Engine: 15 industry website templates, branding engine, SEO meta-tag
generator, static-site export, and client delivery package builder.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import tempfile
import time
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Any, Dict, List, Optional


# ---------------------------------------------------------------------------
# Industry Templates
# ---------------------------------------------------------------------------

INDUSTRY_TEMPLATES: List[Dict[str, Any]] = [
    {"id": "restaurant",       "name": "Restaurant & Food Service",   "color": "#c0392b", "accent": "#e67e22"},
    {"id": "law_firm",         "name": "Law Firm & Legal Services",   "color": "#2c3e50", "accent": "#3b82d4"},
    {"id": "real_estate",      "name": "Real Estate Agency",          "color": "#27ae60", "accent": "#2980b9"},
    {"id": "dental",           "name": "Dental & Medical Practice",   "color": "#16a085", "accent": "#1abc9c"},
    {"id": "fitness",          "name": "Fitness & Personal Training", "color": "#8e44ad", "accent": "#9b59b6"},
    {"id": "salon",            "name": "Hair Salon & Beauty",         "color": "#e91e63", "accent": "#ff4081"},
    {"id": "consulting",       "name": "Business Consulting",         "color": "#1565c0", "accent": "#1976d2"},
    {"id": "photography",      "name": "Photography & Creative",      "color": "#212121", "accent": "#ffd700"},
    {"id": "ecommerce",        "name": "E-Commerce / Retail",         "color": "#ff5722", "accent": "#ff7043"},
    {"id": "nonprofit",        "name": "Nonprofit & Charity",         "color": "#2e7d32", "accent": "#43a047"},
    {"id": "education",        "name": "Education & Tutoring",        "color": "#0288d1", "accent": "#039be5"},
    {"id": "plumbing",         "name": "Plumbing & Home Services",    "color": "#0277bd", "accent": "#01579b"},
    {"id": "accounting",       "name": "Accounting & Finance",        "color": "#37474f", "accent": "#546e7a"},
    {"id": "wedding",          "name": "Wedding Planning & Events",   "color": "#ad1457", "accent": "#e91e63"},
    {"id": "tech_startup",     "name": "Tech Startup / SaaS",         "color": "#311b92", "accent": "#7c5cd8"},
]


# ---------------------------------------------------------------------------
# Data models
# ---------------------------------------------------------------------------

@dataclass
class BusinessInfo:
    business_name: str
    industry_id: str
    tagline: str = ""
    phone: str = ""
    email: str = ""
    address: str = ""
    city: str = ""
    state: str = ""
    zip_code: str = ""
    country: str = "US"
    description: str = ""
    keywords: List[str] = field(default_factory=list)
    social: Dict[str, str] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class WebsitePage:
    page_id: str
    title: str
    slug: str
    content: str           # HTML body content
    meta_description: str = ""
    meta_keywords: str = ""


@dataclass
class GeneratedWebsite:
    business_name: str
    industry_id: str
    pages: List[WebsitePage] = field(default_factory=list)
    seo_report: Dict[str, Any] = field(default_factory=dict)
    created_at: int = field(default_factory=lambda: int(time.time()))

    def to_dict(self) -> Dict[str, Any]:
        return {
            "business_name": self.business_name,
            "industry_id": self.industry_id,
            "page_count": len(self.pages),
            "pages": [p.page_id for p in self.pages],
            "seo_report": self.seo_report,
            "created_at": self.created_at,
        }


# ---------------------------------------------------------------------------
# SEO Engine
# ---------------------------------------------------------------------------

class SEOEngine:
    """Generate meta tags, Open Graph tags, and local-SEO structured data."""

    MAX_TITLE_LENGTH = 60
    MAX_DESCRIPTION_LENGTH = 160

    def generate_meta_tags(self, info: BusinessInfo, page_title: str) -> Dict[str, str]:
        full_title = f"{page_title} | {info.business_name}"
        if len(full_title) > self.MAX_TITLE_LENGTH:
            full_title = full_title[:self.MAX_TITLE_LENGTH - 3] + "..."

        description = info.description or f"{info.business_name} — {info.tagline or page_title}"
        if len(description) > self.MAX_DESCRIPTION_LENGTH:
            description = description[:self.MAX_DESCRIPTION_LENGTH - 3] + "..."

        keywords = ", ".join(info.keywords) if info.keywords else info.business_name

        return {
            "title": full_title,
            "description": description,
            "keywords": keywords,
            "og:title": full_title,
            "og:description": description,
            "og:type": "website",
        }

    def generate_local_schema(self, info: BusinessInfo) -> Dict[str, Any]:
        """Generate JSON-LD LocalBusiness schema markup."""
        schema: Dict[str, Any] = {
            "@context": "https://schema.org",
            "@type": "LocalBusiness",
            "name": info.business_name,
        }
        if info.phone:
            schema["telephone"] = info.phone
        if info.email:
            schema["email"] = info.email
        if info.address:
            schema["address"] = {
                "@type": "PostalAddress",
                "streetAddress": info.address,
                "addressLocality": info.city,
                "addressRegion": info.state,
                "postalCode": info.zip_code,
                "addressCountry": info.country,
            }
        return schema

    def audit_seo(self, pages: List[WebsitePage]) -> Dict[str, Any]:
        """Return a simple SEO audit report for a list of pages."""
        issues: List[str] = []
        warnings: List[str] = []
        for page in pages:
            if not page.meta_description:
                issues.append(f"Page '{page.page_id}' missing meta description")
            elif len(page.meta_description) > self.MAX_DESCRIPTION_LENGTH:
                warnings.append(f"Page '{page.page_id}' meta description too long")
            if not page.meta_keywords:
                warnings.append(f"Page '{page.page_id}' missing meta keywords")

        score = max(0, 100 - len(issues) * 20 - len(warnings) * 5)
        return {
            "score": score,
            "issues": issues,
            "warnings": warnings,
            "pages_audited": len(pages),
        }


# ---------------------------------------------------------------------------
# Branding Engine
# ---------------------------------------------------------------------------

class BrandingEngine:
    """Generate CSS theme + logo placeholder from business info."""

    def generate_css(self, info: BusinessInfo, template: Dict[str, Any]) -> str:
        primary = template["color"]
        accent = template["accent"]
        return f""":root {{
  --brand-primary: {primary};
  --brand-accent: {accent};
  --brand-name: "{info.business_name}";
  --font-heading: 'Georgia', serif;
  --font-body: system-ui, sans-serif;
}}
body {{
  font-family: var(--font-body);
  margin: 0;
  color: #1f2328;
  background: #fff;
}}
header {{
  background: var(--brand-primary);
  color: #fff;
  padding: 1rem 2rem;
}}
header h1 {{
  margin: 0;
  font-size: 1.5rem;
}}
nav a {{
  color: #fff;
  text-decoration: none;
  margin-right: 1.5rem;
  font-size: 0.9rem;
}}
.hero {{
  background: linear-gradient(135deg, var(--brand-primary) 0%, var(--brand-accent) 100%);
  color: #fff;
  padding: 4rem 2rem;
  text-align: center;
}}
.hero h2 {{ font-size: 2rem; margin-bottom: 0.5rem; }}
.cta-btn {{
  display: inline-block;
  background: var(--brand-accent);
  color: #fff;
  padding: 0.75rem 1.5rem;
  border-radius: 4px;
  text-decoration: none;
  margin-top: 1rem;
}}
footer {{
  background: #1f2328;
  color: #ccc;
  text-align: center;
  padding: 1rem;
  font-size: 0.8rem;
}}
"""

    def generate_svg_logo(self, business_name: str, color: str) -> str:
        initials = "".join(w[0].upper() for w in business_name.split()[:2]) or "B"
        return (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="80" height="80">'
            f'<circle cx="40" cy="40" r="40" fill="{color}"/>'
            f'<text x="50%" y="55%" dominant-baseline="middle" text-anchor="middle" '
            f'fill="white" font-size="28" font-family="Georgia,serif">{initials}</text>'
            f'</svg>'
        )


# ---------------------------------------------------------------------------
# Page Builder
# ---------------------------------------------------------------------------

class PageBuilder:
    """Build HTML pages for a business website."""

    def __init__(self, info: BusinessInfo, template: Dict[str, Any]) -> None:
        self.info = info
        self.template = template
        self.seo = SEOEngine()

    def _header(self) -> str:
        nav_pages = ["Home", "About", "Services", "Contact"]
        nav_links = " ".join(
            f'<a href="/{p.lower()}.html">{p}</a>' for p in nav_pages
        )
        return (
            f"<header><h1>{self.info.business_name}</h1>"
            f"<nav>{nav_links}</nav></header>"
        )

    def _footer(self) -> str:
        year = time.strftime("%Y")
        phone = f" | {self.info.phone}" if self.info.phone else ""
        email = f" | {self.info.email}" if self.info.email else ""
        return (
            f"<footer>&copy; {year} {self.info.business_name}{phone}{email}"
            f"<br><small>Copyright &copy; Devin B. Royal. All Rights Reserved.</small></footer>"
        )

    def _wrap(self, page_title: str, body: str, meta: Dict[str, str]) -> str:
        keywords_meta = f'<meta name="keywords" content="{meta.get("keywords","")}">'
        og_tags = "\n".join(
            f'<meta property="{k}" content="{v}">'
            for k, v in meta.items()
            if k.startswith("og:")
        )
        return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{meta["title"]}</title>
<meta name="description" content="{meta["description"]}">
{keywords_meta}
{og_tags}
<link rel="stylesheet" href="style.css">
</head>
<body>
{self._header()}
{body}
{self._footer()}
</body>
</html>"""

    def build_home(self) -> WebsitePage:
        meta = self.seo.generate_meta_tags(self.info, "Home")
        tagline = self.info.tagline or f"Welcome to {self.info.business_name}"
        body = (
            f'<div class="hero"><h2>{self.info.business_name}</h2>'
            f"<p>{tagline}</p>"
            f'<a class="cta-btn" href="contact.html">Contact Us</a></div>'
            f'<main><p>{self.info.description}</p></main>'
        )
        return WebsitePage(
            page_id="home",
            title="Home",
            slug="index",
            content=self._wrap("Home", body, meta),
            meta_description=meta["description"],
            meta_keywords=meta["keywords"],
        )

    def build_about(self) -> WebsitePage:
        meta = self.seo.generate_meta_tags(self.info, "About Us")
        body = (
            f"<main><h2>About {self.info.business_name}</h2>"
            f"<p>{self.info.description or 'Learn more about us.'}</p></main>"
        )
        return WebsitePage(
            page_id="about",
            title="About Us",
            slug="about",
            content=self._wrap("About Us", body, meta),
            meta_description=meta["description"],
            meta_keywords=meta["keywords"],
        )

    def build_services(self) -> WebsitePage:
        meta = self.seo.generate_meta_tags(self.info, "Services")
        industry_name = self.template["name"]
        body = (
            f"<main><h2>Our Services</h2>"
            f"<p>Professional {industry_name} services tailored to your needs.</p>"
            f"<ul><li>Service One</li><li>Service Two</li><li>Service Three</li></ul>"
            f"</main>"
        )
        return WebsitePage(
            page_id="services",
            title="Services",
            slug="services",
            content=self._wrap("Services", body, meta),
            meta_description=meta["description"],
            meta_keywords=meta["keywords"],
        )

    def build_contact(self) -> WebsitePage:
        meta = self.seo.generate_meta_tags(self.info, "Contact")
        phone_line = f"<p>Phone: {self.info.phone}</p>" if self.info.phone else ""
        email_line = f"<p>Email: {self.info.email}</p>" if self.info.email else ""
        addr_line = (
            f"<p>Address: {self.info.address}, {self.info.city}, {self.info.state} {self.info.zip_code}</p>"
            if self.info.address else ""
        )
        body = (
            f"<main><h2>Contact {self.info.business_name}</h2>"
            f"{phone_line}{email_line}{addr_line}"
            f"</main>"
        )
        return WebsitePage(
            page_id="contact",
            title="Contact",
            slug="contact",
            content=self._wrap("Contact", body, meta),
            meta_description=meta["description"],
            meta_keywords=meta["keywords"],
        )


# ---------------------------------------------------------------------------
# Website Generator (orchestrator)
# ---------------------------------------------------------------------------

class WebsiteGenerator:
    """
    Generates a complete multi-page business website for any of the 15
    supported industries.  Runs fully offline with no external dependencies.
    """

    def __init__(self) -> None:
        self.seo = SEOEngine()
        self.branding = BrandingEngine()
        self._templates = {t["id"]: t for t in INDUSTRY_TEMPLATES}

    def list_industries(self) -> List[Dict[str, Any]]:
        return INDUSTRY_TEMPLATES

    def get_template(self, industry_id: str) -> Optional[Dict[str, Any]]:
        return self._templates.get(industry_id)

    def generate(self, info: BusinessInfo) -> GeneratedWebsite:
        """Generate all pages for a business website."""
        template = self._templates.get(info.industry_id)
        if not template:
            raise ValueError(f"Unknown industry: {info.industry_id}")

        builder = PageBuilder(info, template)
        pages = [
            builder.build_home(),
            builder.build_about(),
            builder.build_services(),
            builder.build_contact(),
        ]
        seo_report = self.seo.audit_seo(pages)
        return GeneratedWebsite(
            business_name=info.business_name,
            industry_id=info.industry_id,
            pages=pages,
            seo_report=seo_report,
        )

    def export_to_directory(self, website: GeneratedWebsite, output_dir: str, info: BusinessInfo) -> List[str]:
        """Write all website files to disk and return paths."""
        base = Path(output_dir)
        base.mkdir(parents=True, exist_ok=True)
        created: List[str] = []
        template = self._templates[website.industry_id]

        # Write HTML pages
        for page in website.pages:
            filename = f"{page.slug}.html"
            dest = base / filename
            dest.write_text(page.content, encoding="utf-8")
            created.append(str(dest))

        # Write CSS
        css_path = base / "style.css"
        css_path.write_text(self.branding.generate_css(info, template), encoding="utf-8")
        created.append(str(css_path))

        # Write SVG logo
        logo_path = base / "logo.svg"
        logo_path.write_text(
            self.branding.generate_svg_logo(info.business_name, template["color"]),
            encoding="utf-8"
        )
        created.append(str(logo_path))

        # Write local schema JSON-LD
        schema_path = base / "schema.json"
        schema_path.write_text(
            json.dumps(self.seo.generate_local_schema(info), indent=2),
            encoding="utf-8"
        )
        created.append(str(schema_path))

        # Write manifest
        manifest_path = base / "manifest.json"
        manifest_path.write_text(
            json.dumps(website.to_dict(), indent=2),
            encoding="utf-8"
        )
        created.append(str(manifest_path))

        return created

    def build_client_delivery_package(
        self, info: BusinessInfo, output_dir: str
    ) -> str:
        """Generate website + client README package. Returns directory path."""
        website = self.generate(info)
        site_dir = os.path.join(output_dir, "website")
        self.export_to_directory(website, site_dir, info)

        readme = Path(output_dir) / "DELIVERY_README.md"
        readme.write_text(self._delivery_readme(info, website), encoding="utf-8")

        return output_dir

    def _delivery_readme(self, info: BusinessInfo, website: GeneratedWebsite) -> str:
        return f"""# {info.business_name} — Website Delivery Package

Generated by J1K-WBF-005 Automated Website Business Factory
Copyright © Devin B. Royal. All Rights Reserved.

## Contents

- `website/` — Ready-to-deploy static website ({len(website.pages)} pages)
- `website/style.css` — Brand CSS theme
- `website/logo.svg` — Logo placeholder
- `website/schema.json` — Local Business JSON-LD schema

## Deployment

Upload all files in `website/` to your web host (Netlify, GitHub Pages, Vercel, or any static host).

## SEO Score: {website.seo_report.get("score", "N/A")}/100

{self._format_seo_issues(website.seo_report)}

## Support

For customization, contact your web development partner.
"""

    @staticmethod
    def _format_seo_issues(report: Dict[str, Any]) -> str:
        lines = []
        for issue in report.get("issues", []):
            lines.append(f"- ⚠ {issue}")
        for warning in report.get("warnings", []):
            lines.append(f"- ℹ {warning}")
        return "\n".join(lines) if lines else "No SEO issues found."


# Copyright © Devin B. Royal. All Rights Reserved.
