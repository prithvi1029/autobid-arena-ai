# Auto-refactored by Agentic AI Code Refactoring Agent
import os
import re
import json
import time
import requests
from datetime import datetime
import streamlit as st
from bs4 import BeautifulSoup
from groq import Groq
from dotenv import load_dotenv
from discord_webhook import DiscordWebhook
from urllib.parse import quote_plus, urlparse, parse_qs, unquote

load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
TAVILY_API_KEY = os.getenv("TAVILY_API_KEY", "")
DISCORD_WEBHOOK_URL = os.getenv("DISCORD_WEBHOOK_URL", "")

MEMORY_FILE = "agent_memory.json"
ACTION_LOG_FILE = "agent_action_log.json"

client = Groq(api_key=GROQ_API_KEY) if GROQ_API_KEY else None


# ============================================================
# GROQ
# ============================================================

def call_groq(system_prompt, user_prompt, model="llama-3.1-8b-instant", temperature=0.2, max_tokens=1200):
    """Auto-generated docstring: call_groq performs project-specific logic."""
    if not GROQ_API_KEY:
        return "ERROR: Missing GROQ_API_KEY."

    try:
        response = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=temperature,
            max_tokens=max_tokens,
        )
        return response.choices[0].message.content
    except Exception as e:
        return f"ERROR from Groq: {str(e)}"


# ============================================================
# JSON STORE
# ============================================================

def load_json(path):
    """Auto-generated docstring: load_json performs project-specific logic."""
    if not os.path.exists(path):
        return []
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return []


def save_json(path, data):
    """Auto-generated docstring: save_json performs project-specific logic."""
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def load_memory():
    """Auto-generated docstring: load_memory performs project-specific logic."""
    return load_json(MEMORY_FILE)


def save_memory(memory):
    """Auto-generated docstring: save_memory performs project-specific logic."""
    save_json(MEMORY_FILE, memory)


def clear_memory():
    """Auto-generated docstring: clear_memory performs project-specific logic."""
    save_memory([])


def load_action_log():
    """Auto-generated docstring: load_action_log performs project-specific logic."""
    return load_json(ACTION_LOG_FILE)


def save_action_log(log):
    """Auto-generated docstring: save_action_log performs project-specific logic."""
    save_json(ACTION_LOG_FILE, log)


def clear_action_log():
    """Auto-generated docstring: clear_action_log performs project-specific logic."""
    save_action_log([])


def extract_urls(results):
    """Auto-generated docstring: extract_urls performs project-specific logic."""
    return list(set([r.get("url", "") for r in results if r.get("url")]))


def extract_average_score(text):
    """Auto-generated docstring: extract_average_score performs project-specific logic."""
    match = re.search(r"Average Score[^0-9]*(10|[1-9](?:\.\d+)?)", text, re.IGNORECASE)
    if match:
        return float(match.group(1))

    nums = re.findall(r"\b(10|[1-9](?:\.\d+)?)\b", text)
    if nums:
        return float(nums[-1])

    return 8.0


def build_memory_context(memory, max_items=5):
    """Auto-generated docstring: build_memory_context performs project-specific logic."""
    if not memory:
        return "No previous memory available."

    recent = memory[-max_items:]
    context = []

    for i, item in enumerate(recent, 1):
        context.append(
            f"""
[MEMORY {i}]
Timestamp: {item.get("timestamp")}
Goal: {item.get("goal")}
Average Score: {item.get("average_score")}
Action Taken: {item.get("action_taken", "None")}
Evidence URLs: {item.get("evidence_urls")}
Summary: {item.get("summary", "")[:600]}
"""
        )

    return "\n".join(context)


def summarize_for_memory(final_output):
    """Auto-generated docstring: summarize_for_memory performs project-specific logic."""
    return final_output[:1200]


def save_run_to_memory(goal, results, final_output, evaluation, action_taken):
    """Auto-generated docstring: save_run_to_memory performs project-specific logic."""
    memory = load_memory()

    memory.append({
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "goal": goal,
        "evidence_urls": extract_urls(results),
        "average_score": extract_average_score(evaluation),
        "action_taken": action_taken,
        "summary": summarize_for_memory(final_output),
    })

    memory = memory[-30:]
    save_memory(memory)


def log_action(goal, action, reason, discord_status, urls):
    """Auto-generated docstring: log_action performs project-specific logic."""
    log = load_action_log()

    log.append({
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "goal": goal,
        "action": action,
        "reason": reason,
        "discord_status": discord_status,
        "urls": urls,
    })

    log = log[-50:]
    save_action_log(log)


# ============================================================
# URL CLEANER
# ============================================================

def normalize_url(url):
    """Auto-generated docstring: normalize_url performs project-specific logic."""
    if not url:
        return ""

    url = str(url).strip()

    if "duckduckgo.com/l/?uddg=" in url:
        try:
            parsed = urlparse(url)
            qs = parse_qs(parsed.query)
            if "uddg" in qs:
                return unquote(qs["uddg"][0])
        except Exception:
            return url

    if url.startswith("//"):
        return "https:" + url

    return url


# ============================================================
# SEARCH
# ============================================================

def tavily_search(query, max_results=2):
    """Auto-generated docstring: tavily_search performs project-specific logic."""
    if not TAVILY_API_KEY:
        return []

    try:
        payload = {
            "api_key": TAVILY_API_KEY,
            "query": query,
            "search_depth": "basic",
            "max_results": max_results,
            "include_answer": False,
            "include_raw_content": False,
        }

        response = requests.post("https://api.tavily.com/search", json=payload, timeout=20)

        if response.status_code != 200:
            return []

        data = response.json()
        results = []

        for item in data.get("results", [])[:max_results]:
            results.append({
                "title": str(item.get("title", ""))[:140],
                "url": item.get("url", ""),
                "snippet": str(item.get("content", ""))[:420],
                "query": query,
                "source_engine": "Tavily"
            })

        return results

    except Exception:
        return []


def duckduckgo_search(query, max_results=2):
    """Auto-generated docstring: duckduckgo_search performs project-specific logic."""
    search_urls = [
        f"https://html.duckduckgo.com/html/?q={quote_plus(query)}",
        f"https://lite.duckduckgo.com/lite/?q={quote_plus(query)}",
    ]

    headers = {"User-Agent": "Mozilla/5.0"}
    results = []

    for search_url in search_urls:
        try:
            response = requests.get(search_url, headers=headers, timeout=15)
            soup = BeautifulSoup(response.text, "html.parser")

            for item in soup.select(".result")[:max_results]:
                title_tag = item.select_one(".result__a")
                snippet_tag = item.select_one(".result__snippet")

                title = title_tag.get_text(" ", strip=True) if title_tag else ""
                url = normalize_url(title_tag.get("href")) if title_tag else ""
                snippet = snippet_tag.get_text(" ", strip=True) if snippet_tag else ""

                if title or url or snippet:
                    results.append({
                        "title": title[:140],
                        "url": url,
                        "snippet": snippet[:420],
                        "query": query,
                        "source_engine": "DuckDuckGo"
                    })

            if results:
                return results[:max_results]

        except Exception:
            continue

    return []


def demo_fallback_evidence(goal):
    """Auto-generated docstring: demo_fallback_evidence performs project-specific logic."""
    return [
        {
            "title": "Nimble Documentation",
            "url": "https://docs.nimbleway.com/home",
            "snippet": "Nimble provides web data extraction and search infrastructure for real-time structured web knowledge.",
            "query": goal,
            "source_engine": "Demo Fallback Evidence"
        },
        {
            "title": "ClickHouse Documentation",
            "url": "https://clickhouse.com/docs",
            "snippet": "ClickHouse is a high-performance analytics database suitable for large event streams and monitoring logs.",
            "query": goal,
            "source_engine": "Demo Fallback Evidence"
        },
        {
            "title": "Datadog Documentation",
            "url": "https://docs.datadoghq.com/",
            "snippet": "Datadog provides logs, monitoring, observability, alerting, and dashboards for production systems.",
            "query": goal,
            "source_engine": "Demo Fallback Evidence"
        },
        {
            "title": "Luminai",
            "url": "https://www.luminai.com/",
            "snippet": "Luminai focuses on AI-powered workflow automation for operational and enterprise processes.",
            "query": goal,
            "source_engine": "Demo Fallback Evidence"
        }
    ]


def multi_search(goal, search_provider="Tavily", max_results=2):
    """Auto-generated docstring: multi_search performs project-specific logic."""
    queries = [
        f"{goal} hospital operations AI patient flow command center",
        f"{goal} healthcare workflow automation staff scheduling AI",
        f"{goal} hospital bed management patient throughput AI",
        f"{goal} healthcare operations AI startup market pain points"
    ]

    all_results = []

    for query in queries:
        if search_provider == "Tavily":
            results = tavily_search(query, max_results=max_results)
            if not results:
                results = duckduckgo_search(query, max_results=max_results)
        else:
            results = duckduckgo_search(query, max_results=max_results)
            if not results:
                results = tavily_search(query, max_results=max_results)

        all_results.extend(results)
        time.sleep(0.05)

    unique = {}
    for r in all_results:
        key = r.get("url") or r.get("title")
        if key and key not in unique:
            unique[key] = r

    final_results = list(unique.values())[:8]

    if not final_results:
        final_results = demo_fallback_evidence(goal)

    return queries, final_results


# ============================================================
# CONTEXT BUILDERS
# ============================================================

def build_evidence_context(results, max_items=8, max_snippet_chars=260):
    """Auto-generated docstring: build_evidence_context performs project-specific logic."""
    if not results:
        return "NO WEB RESULTS FOUND."

    evidence = []

    for i, r in enumerate(results[:max_items], 1):
        evidence.append(
            f"""
[EVIDENCE {i}]
Title: {str(r.get("title", ""))[:140]}
URL: {str(r.get("url", ""))[:240]}
Snippet: {str(r.get("snippet", ""))[:max_snippet_chars]}
"""
        )

    return "\n".join(evidence)


# ============================================================
# DISCORD ACTION
# ============================================================

def post_to_discord(message):
    """Auto-generated docstring: post_to_discord performs project-specific logic."""
    if not DISCORD_WEBHOOK_URL:
        return "Discord webhook not configured."

    try:
        webhook = DiscordWebhook(url=DISCORD_WEBHOOK_URL, content=message[:1900])
        response = webhook.execute()
        return f"Posted to Discord. Status code: {response.status_code}"
    except Exception as e:
        return f"Discord posting failed: {str(e)}"


# ============================================================
# MAIN AGENT
# ============================================================

def winning_agent(goal, results, memory_context="No memory used."):
    """Auto-generated docstring: winning_agent performs project-specific logic."""
    evidence_context = build_evidence_context(results)

    system_prompt = """
You are AutoBid Arena AI, a hackathon-winning autonomous multi-agent system.

You simulate:
Planner Agent, Market Research Agent, Opportunity Extraction Agent,
Evidence Validator Agent, Game-Theory Strategy Agent, Risk Analyst Agent,
Action Policy Agent, Memory Agent, QA Checker Agent, and Final Demo Writer Agent.

MISSION:
Find the best AI healthcare OPERATIONS startup opportunity.

Prioritize:
- hospital operations
- patient flow
- staff scheduling
- bed management
- documentation/admin automation
- workflow automation
- operational bottleneck prediction
- healthcare command centers

MEMORY USAGE:
Compare current evidence with memory.
Mention new, repeated, stronger, or weaker opportunities.

ACTION POLICY:
Recommend one action:
- ALERT_NOW: strong opportunity, publish immediately
- WATCHLIST: promising but needs more evidence
- IGNORE: weak/redundant opportunity
- RESEARCH_MORE: evidence is insufficient

STRICT RULES:
- Use only provided evidence and memory.
- Use exact source URLs from evidence.
- Do not invent statistics.
- If evidence is limited, say "Evidence is limited".

GAME-THEORY SCORING:
Score 1-10:
Market Pain, Feasibility, Evidence Strength, Novelty, Demo Fit, Competitive Advantage, Autonomy Fit.

Payoff =
0.20*MarketPain +
0.15*Feasibility +
0.20*EvidenceStrength +
0.15*Novelty +
0.15*DemoFit +
0.10*CompetitiveAdvantage +
0.05*AutonomyFit

Return exactly:

# Executive Summary
# Memory-Aware Insight
# Winning Product Concept
# Top 3 Evidence-Grounded Opportunities
# Game-Theory Payoff Ranking
# Action Decision
Return:
Action:
Reason:
Confidence:
# Why This Wins the Hackathon
# MVP Build Plan
Include live monitoring, evidence extraction, memory comparison, scoring, and Discord/Slack alerting.
# 3-Minute Demo Script
# QA / Hallucination Check
# Self-Evaluation
# Discord-Ready Summary
Under 700 characters.
"""

    user_prompt = f"""
User Goal:
{goal}

Memory:
{memory_context}

Current Web Evidence:
{evidence_context}
"""

    return call_groq(system_prompt, user_prompt, temperature=0.2, max_tokens=1500)


# ============================================================
# ACTION DECISION PARSER
# ============================================================

def parse_action(final_output):
    """Auto-generated docstring: parse_action performs project-specific logic."""
    text = final_output.upper()

    if "ALERT_NOW" in text:
        return "ALERT_NOW"
    if "WATCHLIST" in text:
        return "WATCHLIST"
    if "RESEARCH_MORE" in text:
        return "RESEARCH_MORE"
    if "IGNORE" in text:
        return "IGNORE"

    return "WATCHLIST"


def should_publish_action(action, action_mode_publish):
    """Auto-generated docstring: should_publish_action performs project-specific logic."""
    if not action_mode_publish:
        return False
    return action in ["ALERT_NOW", "WATCHLIST", "RESEARCH_MORE"]


def build_action_message(goal, action, final_output, urls):
    """Auto-generated docstring: build_action_message performs project-specific logic."""
    return f"""
🚨 **AutoBid Arena AI Autonomous Action**

**Goal:** {goal}
**Action:** {action}
**Time:** {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}

**Top Evidence URLs:**
{chr(10).join(urls[:3])}

**Agent Summary:**
{final_output[:1200]}

✅ This message was posted automatically by the agent after monitoring, scoring, memory comparison, and action decision.
"""


# ============================================================
# EVALUATION
# ============================================================

def evaluate_output(goal, results, final_output, memory_enabled=False):
    """Auto-generated docstring: evaluate_output performs project-specific logic."""
    unique_urls = len(set([r.get("url") for r in results if r.get("url")]))
    total_results = len(results)

    system_prompt = """
Evaluate the agent from 1 to 10:
Relevance, Evidence Grounding, Completeness, Actionability,
Novelty, Demo Quality, Autonomy, Strategic Reasoning, Memory Use, Web Action.

Reward:
- exact source URLs
- healthcare operations focus
- game-theory ranking
- memory comparison
- autonomous action decision
- Discord/Slack alerting action

Return concise:
# Score Table
# Average Score
# Strengths
# Weaknesses
# Improvements
"""

    user_prompt = f"""
Goal:
{goal}

Memory Enabled:
{memory_enabled}

Total Results:
{total_results}

Unique URLs:
{unique_urls}

Final Output:
{final_output[:2600]}
"""

    return call_groq(system_prompt, user_prompt, temperature=0.2, max_tokens=850)


def contains_bad_sources(text):
    """Auto-generated docstring: contains_bad_sources performs project-specific logic."""
    patterns = [
        r"Source URL:\s*1\b",
        r"Source URL:\s*2\b",
        r"Source URL:\s*3\b",
        r"Source:\s*1\b",
        r"URL:\s*1\b",
        r"URL:\s*2\b",
        r"URL:\s*3\b",
    ]
    return any(re.search(p, text, re.IGNORECASE) for p in patterns)


def refine_if_needed(goal, results, final_output, evaluation, memory_context):
    """Auto-generated docstring: refine_if_needed performs project-specific logic."""
    avg = extract_average_score(evaluation)
    bad_sources = contains_bad_sources(final_output)

    if avg >= 8.2 and not bad_sources:
        return final_output, evaluation, False

    evidence_context = build_evidence_context(results, max_items=6, max_snippet_chars=220)

    system_prompt = """
Improve output:
- Add explicit Action Decision with ALERT_NOW, WATCHLIST, RESEARCH_MORE, or IGNORE.
- Strengthen autonomous workflow: monitor, reason, rank, remember, alert.
- Use exact source URLs.
- Remove unsupported claims.
- Keep concise.
"""

    user_prompt = f"""
Goal:
{goal}

Memory:
{memory_context}

Evidence:
{evidence_context}

Current Output:
{final_output[:2400]}

Evaluation:
{evaluation[:900]}
"""

    refined = call_groq(system_prompt, user_prompt, temperature=0.2, max_tokens=1300)
    new_eval = evaluate_output(goal, results, refined, memory_enabled=True)

    return refined, new_eval, True


# ============================================================
# SINGLE RUN ORCHESTRATOR
# ============================================================

def run_agent(
    goal,
    search_provider="Tavily",
    max_results=2,
    auto_refine=True,
    memory_enabled=True,
    action_publish=False
):
    """Auto-generated docstring: run_agent performs project-specific logic."""
    memory = load_memory() if memory_enabled else []
    memory_context = build_memory_context(memory) if memory_enabled else "Memory disabled."

    search_queries, results = multi_search(goal, search_provider, max_results)

    final_output = winning_agent(goal, results, memory_context)
    evaluation = evaluate_output(goal, results, final_output, memory_enabled=memory_enabled)

    refined = False
    if auto_refine:
        final_output, evaluation, refined = refine_if_needed(
            goal=goal,
            results=results,
            final_output=final_output,
            evaluation=evaluation,
            memory_context=memory_context,
        )

    action = parse_action(final_output)
    urls = extract_urls(results)

    discord_status = "No action publishing requested."
    if should_publish_action(action, action_publish):
        action_message = build_action_message(goal, action, final_output, urls)
        discord_status = post_to_discord(action_message)

    if memory_enabled:
        save_run_to_memory(goal, results, final_output, evaluation, action_taken=action)

    log_action(
        goal=goal,
        action=action,
        reason="Parsed from Action Decision section.",
        discord_status=discord_status,
        urls=urls
    )

    discord_message = f"""
🚀 **AutoBid Arena AI**

**Goal:** {goal}
**Autonomous Action:** {action}

{final_output}

📊 **Evaluation**
{evaluation}

✅ **Workflow**
Tavily/DuckDuckGo Search → Evidence Validator → Game-Theory Scorer → Memory Agent → Action Policy Agent → Discord Publisher
"""

    return {
        "search_queries": search_queries,
        "results": results,
        "final_output": final_output,
        "evaluation": evaluation,
        "refined": refined,
        "discord_message": discord_message,
        "memory": load_memory(),
        "memory_context": memory_context,
        "action": action,
        "discord_status": discord_status,
        "action_log": load_action_log()
    }


# ============================================================
# CONTINUOUS ACTION LOOP
# ============================================================

def run_continuous_monitoring(
    goal,
    search_provider,
    max_results,
    auto_refine,
    memory_enabled,
    action_publish,
    cycles,
    interval_seconds
):
    """Auto-generated docstring: run_continuous_monitoring performs project-specific logic."""
    cycle_outputs = []

    for i in range(cycles):
        output = run_agent(
            goal=goal,
            search_provider=search_provider,
            max_results=max_results,
            auto_refine=auto_refine,
            memory_enabled=memory_enabled,
            action_publish=action_publish
        )

        cycle_outputs.append({
            "cycle": i + 1,
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "action": output["action"],
            "discord_status": output["discord_status"],
            "evaluation": output["evaluation"],
            "urls": extract_urls(output["results"]),
            "final_output": output["final_output"][:1200]
        })

        if i < cycles - 1:
            time.sleep(interval_seconds)

    return cycle_outputs


# ============================================================
# STREAMLIT UI
# ============================================================

st.set_page_config(
    page_title="AutoBid Arena AI",
    page_icon="🚀",
    layout="wide",
)

st.title("🚀 AutoBid Arena AI")
st.subheader("Continuous-Action Memory-Augmented Web Agent")

st.markdown("""
**Search. Reason. Rank. Remember. Act. Publish.**

This version adds a continuous action layer:
- repeated monitoring cycles  
- action policy decision  
- automatic Discord alerting  
- action logs  
- memory comparison across runs  
""")

with st.sidebar:
    st.header("⚙️ Agent Settings")

    default_provider = "Tavily" if TAVILY_API_KEY else "DuckDuckGo"

    search_provider = st.radio(
        "Search Provider",
        ["Tavily", "DuckDuckGo"],
        index=0 if default_provider == "Tavily" else 1,
    )

    max_results = st.slider(
        "Results per search query",
        min_value=1,
        max_value=3,
        value=2,
        step=1,
    )

    auto_refine = st.checkbox("Auto-refine output quality", value=True)
    memory_enabled = st.checkbox("Enable Memory", value=True)
    show_memory = st.checkbox("Show Memory", value=False)

    st.markdown("### ⚡ Continuous Action")
    action_publish = st.checkbox("Allow autonomous Discord actions", value=False)
    continuous_mode = st.checkbox("Enable Continuous Monitoring Mode", value=False)

    cycles = st.slider("Monitoring cycles", 1, 5, 2)
    interval_seconds = st.slider("Seconds between cycles", 5, 60, 10)

    if st.button("Clear Memory"):
        clear_memory()
        st.success("Memory cleared.")

    if st.button("Clear Action Log"):
        clear_action_log()
        st.success("Action log cleared.")

    st.markdown("---")

    if TAVILY_API_KEY:
        st.success("Tavily key detected.")
    else:
        st.warning("No Tavily key found. DuckDuckGo + fallback evidence will be used.")

goal = st.text_input(
    "Enter your autonomous agent goal:",
    value="Find AI healthcare operations command-center startup opportunities for hospital workflow, patient flow, and staff scheduling",
)

run_button = st.button("🚀 Run AutoBid Arena AI", type="primary")

if show_memory:
    st.subheader("🧠 Agent Memory")
    memory = load_memory()
    if memory:
        st.json(memory)
    else:
        st.info("No memory stored yet.")

if run_button:
    if not GROQ_API_KEY:
        st.error("Missing GROQ_API_KEY.")
    else:
        if continuous_mode:
            with st.spinner("Running continuous autonomous monitoring..."):
                cycle_outputs = run_continuous_monitoring(
                    goal=goal,
                    search_provider=search_provider,
                    max_results=max_results,
                    auto_refine=auto_refine,
                    memory_enabled=memory_enabled,
                    action_publish=action_publish,
                    cycles=cycles,
                    interval_seconds=interval_seconds
                )

            st.success("Continuous monitoring completed.")

            st.subheader("⚡ Continuous Action Results")
            st.json(cycle_outputs)

            st.subheader("📜 Full Action Log")
            st.json(load_action_log())

        else:
            with st.spinner("Running single autonomous action cycle..."):
                output = run_agent(
                    goal=goal,
                    search_provider=search_provider,
                    max_results=max_results,
                    auto_refine=auto_refine,
                    memory_enabled=memory_enabled,
                    action_publish=action_publish
                )

            st.success("Agent completed successfully.")

            if output["refined"]:
                st.info("Agent refined the output to improve hackathon quality.")

            st.info(f"Autonomous Action Decision: {output['action']}")
            st.info(f"Discord Action Status: {output['discord_status']}")

            tab1, tab2, tab3, tab4, tab5, tab6, tab7 = st.tabs(
                [
                    "Search Queries",
                    "Web Evidence",
                    "Memory",
                    "Action Decision",
                    "Final Output",
                    "Evaluation",
                    "Action Log",
                ]
            )

            with tab1:
                st.subheader("Search Queries Used")
                for q in output["search_queries"]:
                    st.write(f"- {q}")

            with tab2:
                st.subheader("Collected Web Evidence")
                for i, r in enumerate(output["results"], 1):
                    st.markdown(f"### Evidence {i}: {r.get('title')}")
                    st.write(r.get("snippet"))
                    st.caption(f"Search Query: {r.get('query')}")
                    st.caption(f"Search Engine: {r.get('source_engine')}")
                    st.caption(f"URL: {r.get('url')}")

            with tab3:
                st.subheader("Memory Used in This Run")
                st.markdown(output["memory_context"])
                st.subheader("Updated Memory Store")
                st.json(output["memory"])

            with tab4:
                st.subheader("Autonomous Action Decision")
                st.markdown(f"### Action: `{output['action']}`")
                st.markdown(f"**Discord Status:** {output['discord_status']}")
                st.markdown("""
Action meanings:
- `ALERT_NOW`: publish immediately  
- `WATCHLIST`: monitor and publish watch alert  
- `RESEARCH_MORE`: publish research-needed alert  
- `IGNORE`: no external action  
""")

            with tab5:
                st.subheader("Final Hackathon Output")
                st.markdown(output["final_output"])

            with tab6:
                st.subheader("Agent Performance Evaluation")
                st.markdown(output["evaluation"])

            with tab7:
                st.subheader("Action Log")
                st.json(output["action_log"])
