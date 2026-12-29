from __future__ import annotations

import importlib
import json
import os
import sys
from pathlib import Path
from typing import Any

from kiteconnect import KiteConnect

import config


def _ensure_subba_on_path() -> None:
    """Add subbaTrading to sys.path so its auth/token modules can be imported."""
    candidates = [
        os.environ.get("SUBBA_TRADING_DIR", ""),
        str(Path(__file__).resolve().parent / "subbaTrading"),
        str(Path(__file__).resolve().parent.parent / "subbaTrading"),
        str(Path.home() / "subbaTrading"),
        "/opt/subbaTrading",
    ]
    for raw in candidates:
        if not raw:
            continue
        p = Path(raw)
        if p.is_dir() and str(p) not in sys.path:
            sys.path.insert(0, str(p))


def _load_creds_json() -> tuple[str, str]:
    """Fallback credential loader matching subbaTrading's .kite_creds.json convention."""
    candidates = [
        os.environ.get("KITE_CREDS_FILE", ""),
        str(Path(__file__).resolve().parent / ".kite_creds.json"),
        str(Path(__file__).resolve().parent / "subbaTrading" / ".kite_creds.json"),
        str(Path(__file__).resolve().parent.parent / "subbaTrading" / ".kite_creds.json"),
        "/opt/nifty-algo/.kite_creds.json",
    ]
    for raw in candidates:
        if not raw:
            continue
        p = Path(raw)
        if not p.is_file():
            continue
        try:
            payload = json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            continue
        if isinstance(payload, dict):
            api_key = str(payload.get("api_key") or payload.get("KITE_API_KEY") or "").strip()
            token = str(payload.get("access_token") or payload.get("KITE_ACCESS_TOKEN") or "").strip()
            if api_key and token:
                return api_key, token
    return "", ""


def _coerce_kite_client(obj: Any, api_key: str) -> KiteConnect | None:
    if isinstance(obj, KiteConnect):
        return obj
    if isinstance(obj, str) and obj.strip() and api_key:
        kite = KiteConnect(api_key=api_key)
        kite.set_access_token(obj.strip())
        return kite
    if isinstance(obj, tuple) and len(obj) == 2:
        k, t = obj
        if isinstance(k, KiteConnect):
            return k
        resolved_key = (str(k or "") or api_key).strip()
        if resolved_key and t:
            kite = KiteConnect(api_key=resolved_key)
            kite.set_access_token(str(t).strip())
            return kite
    if isinstance(obj, dict):
        resolved_key = str(obj.get("api_key") or api_key or "").strip()
        token = str(obj.get("access_token") or "").strip()
        if resolved_key and token:
            kite = KiteConnect(api_key=resolved_key)
            kite.set_access_token(token)
            return kite
    return None


def get_kite_client(force_refresh: bool = False) -> KiteConnect:
    """
    Resolve an authenticated KiteConnect client using subbaTrading's modules first,
    then .kite_creds.json, then environment/config credentials.
    """
    _ensure_subba_on_path()

    api_key = (config.API_KEY or os.environ.get("KITE_API_KEY", "")).strip()
    errors: list[str] = []

    module_candidates: list[tuple[str, tuple[str, ...]]] = [
        ("kite_token", ("get_kite_client", "get_kite", "load_kite", "get_access_token")),
        ("auto_token", ("get_kite_client", "ensure_token", "refresh_token", "get_access_token")),
        ("get_token", ("get_kite_client", "get_access_token", "fetch_access_token")),
    ]

    for mod_name, fn_names in module_candidates:
        try:
            mod = importlib.import_module(mod_name)
        except Exception as exc:
            errors.append(f"{mod_name}: import failed ({exc})")
            continue

        for fn_name in fn_names:
            fn = getattr(mod, fn_name, None)
            if not callable(fn):
                continue
            try:
                raw = fn(force_refresh=force_refresh) if force_refresh else fn()
            except TypeError:
                try:
                    raw = fn()
                except Exception as exc:
                    errors.append(f"{mod_name}.{fn_name}: {exc}")
                    continue
            except Exception as exc:
                errors.append(f"{mod_name}.{fn_name}: {exc}")
                continue

            client = _coerce_kite_client(raw, api_key)
            if client is not None:
                return client

    creds_key, creds_token = _load_creds_json()
    if creds_key and creds_token:
        kite = KiteConnect(api_key=creds_key)
        kite.set_access_token(creds_token)
        return kite

    env_token = (config.ACCESS_TOKEN or os.environ.get("KITE_ACCESS_TOKEN", "")).strip()
    if api_key and env_token:
        kite = KiteConnect(api_key=api_key)
        kite.set_access_token(env_token)
        return kite

    detail = "; ".join(errors[-4:]) if errors else "no subbaTrading token module found"
    raise RuntimeError(
        f"Failed to authenticate KiteConnect via subbaTrading bridge ({detail}). "
        "Set SUBBA_TRADING_DIR, provide .kite_creds.json, or set KITE_API_KEY and KITE_ACCESS_TOKEN."
    )
