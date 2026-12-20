"""Tactical Q&A & optional ChromaDB RAG assistant (strictly env-configured, zero hardcoded keys)."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Dict, List, Optional

try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:
    pass


def answer_match_question_local(question: str, match_summary: Dict[str, Any]) -> str:
    """Fast deterministic tactical Q&A directly over an analyzed `match_summary.json`.

    Works completely offline with ZERO API keys so teams can query match metrics immediately.
    """
    q = question.lower().strip()
    teams = match_summary.get("teams", {})
    t0 = teams.get("0", {})
    t1 = teams.get("1", {})
    players = match_summary.get("players", [])
    events = match_summary.get("events", {})

    t0_name = t0.get("name", "Team A")
    t1_name = t1.get("name", "Team B")

    if any(k in q for k in ("possess", "sahip", "topa")):
        return (
            f"Ball possession: {t0_name} {t0.get('possession_pct', 0):.1f}% vs "
            f"{t1_name} {t1.get('possession_pct', 0):.1f}%."
        )

    if any(k in q for k in ("run", "distance", "kosu", "koşu", "mesafe", "km", "speed", "hiz", "hız")):
        top_runners = sorted(players, key=lambda p: p.get("running_distance_m", 0), reverse=True)[:5]
        lines = [
            f"Team running distance: {t0_name} {t0.get('total_running_distance_m', 0):.0f} m vs "
            f"{t1_name} {t1.get('total_running_distance_m', 0):.0f} m.",
            "Top runners:",
        ]
        for p in top_runners:
            tn = t0_name if p["team_id"] == 0 else t1_name
            lines.append(f"  - {tn} #{p['player_id']}: {p['running_distance_m']:.1f} m")
        return "\n".join(lines)

    if any(k in q for k in ("pass", "pas", "accuracy", "isabet", "zone", "bölge", "bolge")):
        return (
            f"Passing summary:\n"
            f"  - {t0_name}: {t0.get('successful_passes', 0)}/{t0.get('total_passes', 0)} "
            f"({t0.get('pass_accuracy_pct', 0):.1f}% accuracy), zones={t0.get('pass_zones', {})}\n"
            f"  - {t1_name}: {t1.get('successful_passes', 0)}/{t1.get('total_passes', 0)} "
            f"({t1.get('pass_accuracy_pct', 0):.1f}% accuracy), zones={t1.get('pass_zones', {})}"
        )

    if any(k in q for k in ("shot", "cross", "sut", "şut", "orta")):
        return (
            f"Detected high-speed events: {events.get('shots', 0)} shots, "
            f"{events.get('crosses', 0)} crosses (total {events.get('total_shots_and_crosses', 0)})."
        )

    # Default comprehensive match briefing
    return (
        f"Match Overview ({match_summary.get('total_frames', 0)} frames @ {match_summary.get('fps', 25)} FPS):\n"
        f"- Possession: {t0_name} {t0.get('possession_pct', 0):.1f}% | {t1_name} {t1.get('possession_pct', 0):.1f}%\n"
        f"- Running Distance: {t0_name} {t0.get('total_running_distance_m', 0):.0f} m | "
        f"{t1_name} {t1.get('total_running_distance_m', 0):.0f} m\n"
        f"- Passes: {t0_name} {t0.get('successful_passes', 0)}/{t0.get('total_passes', 0)} "
        f"({t0.get('pass_accuracy_pct', 0):.1f}%) | "
        f"{t1_name} {t1.get('successful_passes', 0)}/{t1.get('total_passes', 0)} "
        f"({t1.get('pass_accuracy_pct', 0):.1f}%)\n"
        f"- Shots / Crosses: {events.get('shots', 0)} shots, {events.get('crosses', 0)} crosses."
    )


def answer_match_question_llm(
    question: str,
    match_summary: Dict[str, Any],
    provider: str = "auto",
) -> str:
    """Answer a tactical question using Gemini or OpenAI (loaded from env) with local fallback."""
    chosen = provider.lower().strip()
    gemini_key = os.getenv("GEMINI_API_KEY", "").strip()
    openai_key = os.getenv("OPENAI_API_KEY", "").strip()

    if chosen == "auto":
        if gemini_key:
            chosen = "gemini"
        elif openai_key:
            chosen = "openai"
        else:
            return answer_match_question_local(question, match_summary)

    context_json = json.dumps(match_summary, indent=2)
    prompt = (
        "You are Sportation's tactical football analyst assistant. "
        "Answer the coach's question accurately using ONLY the measured match data below. "
        "Be concise, quantitative, and do not invent statistics.\n\n"
        f"MATCH DATA (JSON):\n{context_json}\n\n"
        f"QUESTION: {question}"
    )

    if chosen == "gemini" and gemini_key:
        try:
            from google import genai

            client = genai.Client(api_key=gemini_key)
            resp = client.models.generate_content(model="gemini-2.5-flash", contents=prompt)
            if resp.text:
                return resp.text.strip()
        except Exception:
            pass

    if chosen == "openai" and openai_key:
        try:
            from openai import OpenAI

            client = OpenAI(api_key=openai_key)
            resp = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[{"role": "user", "content": prompt}],
                temperature=0.2,
            )
            content = resp.choices[0].message.content
            if content:
                return content.strip()
        except Exception:
            pass

    return answer_match_question_local(question, match_summary)


class SeasonRAGIndex:
    """Optional ChromaDB + SentenceTransformer vector store for multi-week season CSV analytics."""

    def __init__(
        self,
        persist_dir: str | Path = "chroma_db",
        embedding_model: str = "all-MiniLM-L6-v2",
    ) -> None:
        import chromadb
        from sentence_transformers import SentenceTransformer

        self.persist_dir = Path(persist_dir)
        self.persist_dir.mkdir(parents=True, exist_ok=True)
        self.model = SentenceTransformer(embedding_model)
        self.client = chromadb.PersistentClient(path=str(self.persist_dir))
        self.collection = self.client.get_or_create_collection("sportation_matches")

    def ingest_csv_directory(self, results_dir: str | Path) -> int:
        """Ingest all `.csv` files under `results_dir` into ChromaDB with source metadata."""
        import pandas as pd

        base = Path(results_dir)
        if not base.exists():
            raise FileNotFoundError(f"Results directory not found: {base}")

        ingested = 0
        for csv_file in sorted(base.rglob("*.csv")):
            df = pd.read_csv(csv_file)
            docs: List[str] = []
            metas: List[Dict[str, str]] = []
            ids: List[str] = []
            for idx, row in df.iterrows():
                docs.append(row.to_json())
                metas.append(
                    {
                        "source_file": str(csv_file.relative_to(base)),
                        "folder": csv_file.parent.name,
                    }
                )
                ids.append(f"{csv_file.stem}_{csv_file.parent.name}_{idx}")

            if docs:
                embeddings = self.model.encode(docs).tolist()
                self.collection.upsert(
                    documents=docs,
                    metadatas=metas,
                    ids=ids,
                    embeddings=embeddings,
                )
                ingested += len(docs)
        return ingested

    def query(self, question: str, top_k: int = 10) -> List[str]:
        """Retrieve top-k semantically relevant match records."""
        q_emb = self.model.encode([question]).tolist()
        res = self.collection.query(query_embeddings=q_emb, n_results=top_k)
        return res["documents"][0] if res and res.get("documents") else []
