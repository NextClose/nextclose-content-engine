"""Module 4 : distribution via les API officielles. Jamais sans validation humaine (--confirm).

LinkedIn : POST /rest/posts (texte du post). Le carrousel PDF se publie à la main tant que l'API Documents
n'est pas branchée (elle demande un upload en plusieurs étapes).
Instagram : carrousel via l'API Graph. Les images doivent être en ligne (URL publique, ex. stockage Supabase).
Non testé en réel à ce jour : faire un premier essai sur un compte de test.
"""
from __future__ import annotations

import os
import time

import requests

from .schema import Package

GRAPH = "https://graph.facebook.com/v21.0"


def linkedin_text(pkg: Package) -> str:
    p = pkg.content_package.assets.linkedin_post
    return f"{p.hook}\n\n{p.body}\n\n{p.call_to_action}"


def instagram_caption(pkg: Package) -> str:
    slides = pkg.content_package.assets.instagram_carousel.slides
    return slides[0].text.replace("\n", " ") + "\n\n" + pkg.content_package.editorial_thesis


def publish_linkedin(pkg: Package) -> dict:
    token, author = os.getenv("LINKEDIN_ACCESS_TOKEN"), os.getenv("LINKEDIN_AUTHOR_URN")
    if not token or not author:
        return {"ok": False, "error": "LINKEDIN_ACCESS_TOKEN et LINKEDIN_AUTHOR_URN requis dans .env"}
    r = requests.post(
        "https://api.linkedin.com/rest/posts",
        headers={"Authorization": f"Bearer {token}", "LinkedIn-Version": "202511", "X-Restli-Protocol-Version": "2.0.0", "Content-Type": "application/json"},
        json={"author": author, "commentary": linkedin_text(pkg), "visibility": "PUBLIC",
              "distribution": {"feedDistribution": "MAIN_FEED", "targetEntities": [], "thirdPartyDistributionChannels": []},
              "lifecycleState": "PUBLISHED", "isReshareDisabledByAuthor": False},
        timeout=30,
    )
    return {"ok": r.status_code in (200, 201), "status": r.status_code, "id": r.headers.get("x-restli-id"), "detail": r.text[:300]}


def publish_instagram_carousel(pkg: Package, image_urls: list[str]) -> dict:
    token, user = os.getenv("INSTAGRAM_ACCESS_TOKEN"), os.getenv("INSTAGRAM_USER_ID")
    if not token or not user:
        return {"ok": False, "error": "INSTAGRAM_ACCESS_TOKEN et INSTAGRAM_USER_ID requis dans .env"}
    if not 2 <= len(image_urls) <= 10:
        return {"ok": False, "error": "Un carrousel Instagram demande 2 à 10 images en ligne (URL publiques)"}
    children = []
    for url in image_urls:
        r = requests.post(f"{GRAPH}/{user}/media", data={"image_url": url, "is_carousel_item": "true", "access_token": token}, timeout=30)
        if r.status_code != 200:
            return {"ok": False, "step": "image", "detail": r.text[:300]}
        children.append(r.json()["id"])
    r = requests.post(f"{GRAPH}/{user}/media", data={"media_type": "CAROUSEL", "children": ",".join(children), "caption": instagram_caption(pkg), "access_token": token}, timeout=30)
    if r.status_code != 200:
        return {"ok": False, "step": "carrousel", "detail": r.text[:300]}
    creation = r.json()["id"]
    time.sleep(5)
    r = requests.post(f"{GRAPH}/{user}/media_publish", data={"creation_id": creation, "access_token": token}, timeout=30)
    return {"ok": r.status_code == 200, "detail": r.text[:300]}
