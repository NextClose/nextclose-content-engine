"""Contrat d'interface du package de contenu (content_package.json), section 4 du blueprint."""
from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, Field


class SourceInput(BaseModel):
    type: str
    raw_text: str
    context_tag: str = "general"


class LinkedInPost(BaseModel):
    character_count: Optional[int] = None
    hook: str
    body: str
    call_to_action: str


class LinkedInSlide(BaseModel):
    slide_number: int
    badge: str
    headline: str
    subheadline: str = ""


class LinkedInCarousel(BaseModel):
    title: str
    total_slides: int
    slides: list[LinkedInSlide] = Field(min_length=6, max_length=8)


class IgSlide(BaseModel):
    slide: int
    text: str


class IgCarousel(BaseModel):
    theme: str = "charcoal_minimalist"
    aspect_ratio: str = "4:5"
    slides: list[IgSlide] = Field(min_length=5, max_length=5)


class ReelLine(BaseModel):
    timestamp: str
    audio: str


class IgReel(BaseModel):
    target_duration_seconds: int = Field(le=45)
    hook_3s: str
    visual_direction: str
    script: list[ReelLine]


class Story(BaseModel):
    step: int
    type: Literal["problem_statement", "proof_reveal", "system_solution", "interactive_poll"]
    content: str
    options: Optional[list[str]] = None


class Assets(BaseModel):
    linkedin_post: LinkedInPost
    linkedin_carousel: LinkedInCarousel
    instagram_carousel: IgCarousel
    instagram_reel: IgReel
    instagram_stories: list[Story] = Field(min_length=4, max_length=4)


class ContentPackage(BaseModel):
    editorial_thesis: str
    selected_angle: str
    assets: Assets


class CriticEvaluation(BaseModel):
    score: float = Field(ge=0, le=20)
    verdict: Literal["APPROVED", "REWRITE", "HUMAN_REVIEW"]
    notes: str


class Package(BaseModel):
    batch_id: str
    source_input: SourceInput
    content_package: ContentPackage
    critic_evaluation: Optional[CriticEvaluation] = None
