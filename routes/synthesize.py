"""Text-to-speech (/api/synthesize) and Gemini Voice Design."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

import tts_engine

from routes.abbr_store import _load_abbreviations
from routes.common import OUTPUTS_DIR, _load_chat_config, _synth_payload


class SynthesizeRequest(BaseModel):
    text: str
    gender: str = "male"
    voice_id: str | None = None
    engine: str = "edge"
    region: str = "north"
    style_prompt: str = ""
    tts_model: str | None = None
    dsp: dict[str, Any] = Field(default_factory=dict)


class DesignVoiceRequest(BaseModel):
    display_name: str = "Custom Vietnamese Voice"
    gender: str = "male"
    prompt_input: str
    base_voice: str | None = None


router = APIRouter()


@router.post("/api/synthesize")
async def synthesize(req: SynthesizeRequest) -> dict[str, Any]:
    cfg = _load_chat_config()
    try:
        res = await tts_engine.synthesize_with_dsp(
            text=req.text,
            gender=req.gender,
            voice_id=req.voice_id,
            dsp_params=req.dsp,
            outputs_dir=OUTPUTS_DIR,
            engine=req.engine,
            api_key=cfg.get("gemini_api_key", ""),
            tts_model=req.tts_model or cfg.get("tts_model", "gemini-3.8-flash-tts"),
            style_prompt=req.style_prompt,
            region=req.region,
            abbreviations=_load_abbreviations(for_tts=True),
        )
        return _synth_payload(res, req.engine)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.post("/api/gemini/design-voice")
async def gemini_design_voice(req: DesignVoiceRequest) -> dict[str, Any]:
    cfg = _load_chat_config()
    try:
        return await tts_engine.create_or_remix_gemini_voice(
            api_key=cfg.get("gemini_api_key", ""),
            display_name=req.display_name,
            gender=req.gender,
            prompt_input=req.prompt_input,
            outputs_dir=OUTPUTS_DIR,
            base_voice=req.base_voice,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
