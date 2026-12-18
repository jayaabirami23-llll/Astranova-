"""External coding platform integrations (LeetCode, Codeforces, GitHub, HackerRank)."""

from __future__ import annotations

import asyncio
from collections import defaultdict
from datetime import datetime, timezone
import json
import re
from typing import Any, Dict, List

import httpx

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
)

TAG_TO_TOPIC = {
    "array": "Arrays & Hashing",
    "hash table": "Arrays & Hashing",
    "prefix sum": "Arrays & Hashing",
    "matrix": "Arrays & Hashing",
    "counting": "Arrays & Hashing",
    "string": "Strings",
    "two pointers": "Two Pointers",
    "sliding window": "Sliding Window",
    "stack": "Stack & Queue",
    "queue": "Stack & Queue",
    "monotonic stack": "Stack & Queue",
    "monotonic queue": "Stack & Queue",
    "binary search": "Binary Search",
    "linked list": "Linked List",
    "tree": "Trees",
    "binary tree": "Trees",
    "binary search tree": "Trees",
    "trie": "Trees",
    "trees": "Trees",
    "graph": "Graphs",
    "graph theory": "Graphs",
    "graphs": "Graphs",
    "depth-first search": "Graphs",
    "breadth-first search": "Graphs",
    "dfs and similar": "Graphs",
    "shortest paths": "Graphs",
    "topological sort": "Graphs",
    "union find": "Graphs",
    "dynamic programming": "Dynamic Programming",
    "dp": "Dynamic Programming",
    "memoization": "Dynamic Programming",
    "greedy": "Greedy",
    "backtracking": "Backtracking",
    "bit manipulation": "Bit Manipulation",
    "bitmasks": "Bit Manipulation",
    "database": "SQL",
    "sql": "SQL",
    "math": "Math & Number Theory",
    "number theory": "Math & Number Theory",
    "combinatorics": "Math & Number Theory",
    "sorting": "Sorting",
    "heap (priority queue)": "Heap / Priority Queue",
    "data structures": "Arrays & Hashing",
    "implementation": "Implementation",
    "recursion": "Recursion",
    "divide and conquer": "Divide & Conquer",
}


def normalize_topic(raw_tag: str) -> str:
    """Map platform-specific tag names into unified DSA topic buckets."""
    key = raw_tag.strip().lower()
    return TAG_TO_TOPIC.get(key, raw_tag.strip().title())


GENERIC_TOPICS = {
    "Arrays & Hashing",
    "Strings",
    "Math & Number Theory",
    "Sorting",
    "Implementation",
    "Simulation",
}


def pick_primary_topic(tags: List[str], fallback: str = "Arrays & Hashing") -> str:
    """Pick the most specific DSA topic from a list of tags (preferring Graphs/Trees/DP/Stack/etc. over Array)."""
    if not tags:
        return normalize_topic(fallback)
    normalized = [normalize_topic(t) for t in tags if t]
    for topic in normalized:
        if topic not in GENERIC_TOPICS:
            return topic
    return normalized[0] if normalized else normalize_topic(fallback)


def _aggregate_topics(items: List[tuple[str, int]]) -> List[Dict[str, Any]]:
    counts: Dict[str, int] = defaultdict(int)
    for raw_name, solved_count in items:
        if solved_count > 0:
            topic = normalize_topic(raw_name)
            # Use max within the same platform so overlapping tags (e.g. Tree + Binary Tree) aren't double-counted.
            if solved_count > counts[topic]:
                counts[topic] = solved_count
    sorted_topics = sorted(counts.items(), key=lambda kv: kv[1], reverse=True)
    return [{"topic": k, "solved": v} for k, v in sorted_topics[:16]]


async def fetch_leetcode_question_meta(title_slug: str, client: httpx.AsyncClient) -> Dict[str, Any]:
    """Fetch real difficulty and topic tags for a LeetCode problem by slug."""
    if not title_slug:
        return {}
    query = """
    query questionMeta($slug: String!) {
      question(titleSlug: $slug) {
        difficulty
        topicTags { name }
      }
    }
    """
    try:
        resp = await client.post(
            "https://leetcode.com/graphql",
            json={"query": query, "variables": {"slug": title_slug}},
            headers={
                "Content-Type": "application/json",
                "Referer": "https://leetcode.com",
                "User-Agent": USER_AGENT,
            },
            timeout=10.0,
        )
        if resp.status_code != 200:
            return {}
        q = (resp.json().get("data") or {}).get("question") or {}
        tags = [t.get("name") for t in (q.get("topicTags") or []) if t.get("name")]
        diff = q.get("difficulty")
        return {
            "difficulty": diff if diff in ("Easy", "Medium", "Hard") else "",
            "tags": tags,
        }
    except Exception:
        return {}


async def sync_leetcode(username: str, client: httpx.AsyncClient) -> Dict[str, Any]:
    """Fetch solved counts, topic breakdown, contest rating, and recent AC submissions from LeetCode."""
    query = """
    query getUserProfile($username: String!) {
      matchedUser(username: $username) {
        username
        profile {
          realName
          ranking
          userAvatar
        }
        submitStats {
          acSubmissionNum {
            difficulty
            count
          }
        }
        tagProblemCounts {
          fundamental { tagName problemsSolved }
          intermediate { tagName problemsSolved }
          advanced { tagName problemsSolved }
        }
        userCalendar {
          streak
          totalActiveDays
        }
        badges {
          displayName
        }
      }
      userContestRanking(username: $username) {
        rating
        globalRanking
        attendedContestsCount
        topPercentage
      }
      recentAcSubmissionList(username: $username, limit: 15) {
        title
        titleSlug
        timestamp
      }
    }
    """
    resp = await client.post(
        "https://leetcode.com/graphql",
        json={"query": query, "variables": {"username": username.strip()}},
        headers={
            "Content-Type": "application/json",
            "Referer": "https://leetcode.com",
            "User-Agent": USER_AGENT,
        },
        timeout=15.0,
    )
    resp.raise_for_status()
    payload = resp.json()
    data = payload.get("data") or {}
    user = data.get("matchedUser")
    if not user:
        raise ValueError(f"LeetCode user '{username}' was not found.")

    counts = {"All": 0, "Easy": 0, "Medium": 0, "Hard": 0}
    for row in (user.get("submitStats") or {}).get("acSubmissionNum") or []:
        diff = row.get("difficulty")
        if diff in counts:
            counts[diff] = int(row.get("count") or 0)

    tag_groups = user.get("tagProblemCounts") or {}
    raw_tag_pairs: List[tuple[str, int]] = []
    for bucket in ("fundamental", "intermediate", "advanced"):
        for item in tag_groups.get(bucket) or []:
            raw_tag_pairs.append((item.get("tagName", ""), int(item.get("problemsSolved") or 0)))

    contest = data.get("userContestRanking") or {}
    rating = int(round(float(contest.get("rating") or 0)))
    cal = user.get("userCalendar") or {}
    profile = user.get("profile") or {}
    badges = user.get("badges") or []
    recent_raw = data.get("recentAcSubmissionList") or []
    metas = await asyncio.gather(
        *(fetch_leetcode_question_meta(item.get("titleSlug") or "", client) for item in recent_raw),
        return_exceptions=True,
    )
    recent: List[Dict[str, Any]] = []
    for item, meta in zip(recent_raw, metas):
        enriched = dict(item)
        if isinstance(meta, dict):
            if meta.get("difficulty"):
                enriched["difficulty"] = meta["difficulty"]
            if meta.get("tags"):
                enriched["tags"] = meta["tags"]
        recent.append(enriched)

    rank_val = profile.get("ranking")
    rank_label = f"Global #{rank_val:,}" if isinstance(rank_val, int) and rank_val > 0 else "Unranked"

    return {
        "platform": "leetcode",
        "username": user.get("username") or username.strip(),
        "status": "synced",
        "status_message": "Live synced via LeetCode GraphQL API",
        "total_solved": counts["All"],
        "easy_solved": counts["Easy"],
        "medium_solved": counts["Medium"],
        "hard_solved": counts["Hard"],
        "rating": rating,
        "rank_label": rank_label,
        "badges_count": len(badges),
        "raw_data": {
            "realName": profile.get("realName") or "",
            "avatarUrl": profile.get("userAvatar") or "",
            "streak": int(cal.get("streak") or 0),
            "totalActiveDays": int(cal.get("totalActiveDays") or 0),
            "contestRanking": contest,
            "topics": _aggregate_topics(raw_tag_pairs),
            "recentSubmissions": recent,
        },
        "last_synced_at": datetime.now(timezone.utc).isoformat(),
    }


async def sync_codeforces(username: str, client: httpx.AsyncClient) -> Dict[str, Any]:
    """Fetch user rating and unique solved problem analytics from Codeforces official REST API."""
    handle = username.strip()
    info_resp = await client.get(
        f"https://codeforces.com/api/user.info?handles={handle}",
        headers={"User-Agent": USER_AGENT},
        timeout=15.0,
    )
    info_resp.raise_for_status()
    info_json = info_resp.json()
    if info_json.get("status") != "OK" or not info_json.get("result"):
        raise ValueError(info_json.get("comment") or f"Codeforces user '{handle}' not found.")
    user_info = info_json["result"][0]

    sub_resp = await client.get(
        f"https://codeforces.com/api/user.status?handle={handle}&from=1&count=1500",
        headers={"User-Agent": USER_AGENT},
        timeout=20.0,
    )
    sub_resp.raise_for_status()
    sub_json = sub_resp.json()
    submissions = sub_json.get("result") or [] if sub_json.get("status") == "OK" else []

    solved_keys = set()
    easy = medium = hard = 0
    tag_counts: Dict[str, int] = defaultdict(int)
    recent: List[Dict[str, Any]] = []

    for sub in submissions:
        if sub.get("verdict") != "OK":
            continue
        prob = sub.get("problem") or {}
        key = (prob.get("contestId"), prob.get("index"), prob.get("name"))
        if key in solved_keys:
            continue
        solved_keys.add(key)

        prob_rating = prob.get("rating")
        if prob_rating is None or prob_rating <= 1100:
            easy += 1
        elif prob_rating <= 1500:
            medium += 1
        else:
            hard += 1

        tags = prob.get("tags") or []
        for tag in tags:
            tag_counts[tag] += 1

        if len(recent) < 12:
            cid = prob.get("contestId")
            idx = prob.get("index")
            url = (
                f"https://codeforces.com/contest/{cid}/problem/{idx}"
                if cid and idx
                else ""
            )
            recent.append(
                {
                    "title": f"{idx}. {prob.get('name')}" if idx else prob.get("name", "Problem"),
                    "rating": prob_rating,
                    "tags": tags[:4],
                    "url": url,
                }
            )

    rating = int(user_info.get("rating") or 0)
    rank_label = str(user_info.get("rank") or "unrated").title()

    return {
        "platform": "codeforces",
        "username": user_info.get("handle") or handle,
        "status": "synced",
        "status_message": "Live synced via Codeforces REST API",
        "total_solved": len(solved_keys),
        "easy_solved": easy,
        "medium_solved": medium,
        "hard_solved": hard,
        "rating": rating,
        "rank_label": rank_label,
        "badges_count": 1 if user_info.get("maxRating") else 0,
        "raw_data": {
            "handle": user_info.get("handle") or handle,
            "maxRating": int(user_info.get("maxRating") or 0),
            "maxRank": str(user_info.get("maxRank") or "unrated").title(),
            "topics": _aggregate_topics(list(tag_counts.items())),
            "recentSubmissions": recent,
        },
        "last_synced_at": datetime.now(timezone.utc).isoformat(),
    }


async def sync_github(username: str, client: httpx.AsyncClient) -> Dict[str, Any]:
    """Fetch public repositories, stars, and language breakdown from GitHub REST API."""
    handle = username.strip()
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": USER_AGENT,
    }
    user_resp = await client.get(f"https://api.github.com/users/{handle}", headers=headers, timeout=15.0)
    if user_resp.status_code == 404:
        raise ValueError(f"GitHub user '{handle}' was not found.")
    user_resp.raise_for_status()
    user_data = user_resp.json()

    repos_resp = await client.get(
        f"https://api.github.com/users/{handle}/repos?sort=updated&per_page=20",
        headers=headers,
        timeout=15.0,
    )
    repos_resp.raise_for_status()
    repos_data = repos_resp.json()

    lang_counts: Dict[str, int] = defaultdict(int)
    total_stars = 0
    repos_summary: List[Dict[str, Any]] = []
    for repo in repos_data:
        if repo.get("fork"):
            continue
        stars = int(repo.get("stargazers_count") or 0)
        total_stars += stars
        lang = repo.get("language")
        if lang:
            lang_counts[lang] += 1
        repos_summary.append(
            {
                "name": repo.get("name"),
                "description": repo.get("description") or "",
                "language": lang or "Other",
                "stars": stars,
                "url": repo.get("html_url") or "",
                "homepage": repo.get("homepage") or "",
                "updatedAt": repo.get("updated_at") or "",
            }
        )

    top_langs = [
        {"language": k, "repos": v}
        for k, v in sorted(lang_counts.items(), key=lambda kv: kv[1], reverse=True)
    ]
    public_repos = int(user_data.get("public_repos") or len(repos_summary))

    return {
        "platform": "github",
        "username": user_data.get("login") or handle,
        "status": "synced",
        "status_message": "Live synced via GitHub REST API",
        "total_solved": public_repos,
        "easy_solved": 0,
        "medium_solved": 0,
        "hard_solved": 0,
        "rating": total_stars,
        "rank_label": f"{public_repos} Public Repos",
        "badges_count": len(top_langs),
        "raw_data": {
            "publicRepos": public_repos,
            "followers": int(user_data.get("followers") or 0),
            "avatarUrl": user_data.get("avatar_url") or "",
            "topLanguages": top_langs,
            "repos": repos_summary[:12],
        },
        "last_synced_at": datetime.now(timezone.utc).isoformat(),
    }


async def sync_hackerrank(username: str, client: httpx.AsyncClient) -> Dict[str, Any]:
    """Attempt to fetch HackerRank public profile, badges, and recent challenges."""
    handle = username.strip()
    headers = {
        "User-Agent": USER_AGENT,
        "Accept": "application/json",
    }
    profile_url = f"https://www.hackerrank.com/rest/contests/master/hackers/{handle}/profile"
    badges_url = f"https://www.hackerrank.com/rest/contests/master/hackers/{handle}/badges"
    recent_url = f"https://www.hackerrank.com/rest/contests/master/hackers/{handle}/recent_challenges?limit=15"

    prof_resp = await client.get(profile_url, headers=headers, timeout=15.0)
    if prof_resp.status_code == 404:
        raise ValueError(f"HackerRank user '{handle}' was not found.")
    if prof_resp.status_code in (403, 429):
        raise ValueError(
            "HackerRank blocked automated profile lookup (HTTP "
            f"{prof_resp.status_code}). Use 'Update Manually' to keep your HackerRank stats synced."
        )
    prof_resp.raise_for_status()
    prof_json = prof_resp.json()
    model = prof_json.get("model") or {}
    if not model:
        raise ValueError("HackerRank returned an empty profile response.")

    badges_list: List[Dict[str, Any]] = []
    solved_from_badges = 0
    try:
        b_resp = await client.get(badges_url, headers=headers, timeout=12.0)
        if b_resp.status_code == 200:
            b_models = b_resp.json().get("models") or []
            for badge in b_models:
                stars = int(badge.get("stars") or 0)
                solved = int(badge.get("solved") or 0)
                solved_from_badges += solved
                if stars > 0 or solved > 0:
                    badges_list.append(
                        {
                            "name": badge.get("badge_name") or badge.get("badge_type") or "Badge",
                            "stars": stars,
                            "solved": solved,
                        }
                    )
    except Exception:
        pass

    recent_list: List[Dict[str, Any]] = []
    try:
        r_resp = await client.get(recent_url, headers=headers, timeout=12.0)
        if r_resp.status_code == 200:
            for item in (r_resp.json().get("models") or [])[:12]:
                recent_list.append(
                    {
                        "title": item.get("name") or "Challenge",
                        "url": f"https://www.hackerrank.com{item.get('url')}" if item.get("url") else "",
                    }
                )
    except Exception:
        pass

    top_badge = max(badges_list, key=lambda b: b.get("stars", 0), default=None)
    rank_label = (
        f"{top_badge['stars']}★ {top_badge['name']}"
        if top_badge and top_badge.get("stars", 0) > 0
        else f"Level {model.get('level', 1)}"
    )

    topics = [
        {"topic": normalize_topic(b["name"]), "solved": b.get("solved", 0)}
        for b in badges_list
        if b.get("solved", 0) > 0
    ]

    return {
        "platform": "hackerrank",
        "username": model.get("username") or handle,
        "status": "synced",
        "status_message": "Live synced via HackerRank public profile endpoint",
        "total_solved": solved_from_badges,
        "easy_solved": solved_from_badges,
        "medium_solved": 0,
        "hard_solved": 0,
        "rating": int(model.get("level") or 0),
        "rank_label": rank_label,
        "badges_count": len(badges_list),
        "raw_data": {
            "name": model.get("name") or "",
            "country": model.get("country") or "",
            "badges": badges_list,
            "topics": topics,
            "recentSubmissions": recent_list,
        },
        "last_synced_at": datetime.now(timezone.utc).isoformat(),
    }


def _codechef_star_label(rating: int) -> str:
    if rating >= 2500:
        return "7★ Coder"
    if rating >= 2200:
        return "6★ Coder"
    if rating >= 2000:
        return "5★ Coder"
    if rating >= 1800:
        return "4★ Coder"
    if rating >= 1600:
        return "3★ Coder"
    if rating >= 1400:
        return "2★ Coder"
    if rating > 0:
        return "1★ Coder"
    return "Unrated"


async def sync_codechef(username: str, client: httpx.AsyncClient) -> Dict[str, Any]:
    """Fetch rating, star rank, contest history, and solved count from CodeChef public profile."""
    handle = username.strip()
    url = f"https://www.codechef.com/users/{handle}"
    resp = await client.get(
        url,
        headers={"User-Agent": USER_AGENT},
        follow_redirects=True,
        timeout=15.0,
    )
    if resp.status_code == 404 or "Could not find user" in resp.text:
        raise ValueError(f"CodeChef user '{handle}' was not found.")
    if resp.status_code in (403, 429):
        raise ValueError(
            f"CodeChef temporarily blocked automated lookup (HTTP {resp.status_code}). Use 'Manual' to update stats."
        )
    resp.raise_for_status()
    html = resp.text

    if "rating-number" not in html and "Total Problems Solved" not in html:
        raise ValueError(f"CodeChef user '{handle}' was not found.")

    contests: List[Dict[str, Any]] = []
    all_rating_match = re.search(r"all_rating\s*=\s*(\[.*?\]);", html, re.DOTALL)
    if all_rating_match:
        try:
            contests = json.loads(all_rating_match.group(1))
        except Exception:
            contests = []

    rating = 0
    highest_rating = 0
    if contests:
        ratings_vals = [int(c.get("rating") or 0) for c in contests if str(c.get("rating") or "").isdigit()]
        if ratings_vals:
            rating = ratings_vals[-1]
            highest_rating = max(ratings_vals)
    else:
        r_match = re.search(r'class=["\']rating-number["\'][^>]*>\s*(\d+)', html)
        if r_match:
            rating = int(r_match.group(1))
        h_match = re.search(r"Highest Rating\s*(\d+)", html)
        if h_match:
            highest_rating = int(h_match.group(1))

    solved_match = re.search(r"Total Problems Solved:\s*(\d+)", html)
    total_solved = int(solved_match.group(1)) if solved_match else 0

    star_div = re.search(r'class=["\']rating-star["\'][^>]*>(.*?)</div>', html, re.DOTALL)
    stars = star_div.group(1).count("&#9733;") if star_div else 0
    rank_label = f"{stars}★ Coder" if stars > 0 else _codechef_star_label(rating)

    # Approximate difficulty split from rating/volume when exact split isn't exposed on profile
    hard = round(total_solved * 0.15) if rating >= 1600 else round(total_solved * 0.08)
    medium = round(total_solved * 0.40)
    easy = max(0, total_solved - medium - hard)

    recent_contests = [
        {
            "title": f"{c.get('name') or c.get('code')} (Rank #{c.get('rank') or '-'})",
            "rating": int(c.get("rating") or 0) if str(c.get("rating") or "").isdigit() else 0,
            "code": c.get("code") or "",
        }
        for c in reversed(contests[-10:])
    ]

    return {
        "platform": "codechef",
        "username": handle,
        "status": "synced",
        "status_message": "Live synced via CodeChef public profile",
        "total_solved": total_solved,
        "easy_solved": easy,
        "medium_solved": medium,
        "hard_solved": hard,
        "rating": rating,
        "rank_label": rank_label,
        "badges_count": stars,
        "raw_data": {
            "highestRating": highest_rating,
            "contestsAttended": len(contests),
            "stars": stars,
            "topics": [],
            "recentSubmissions": recent_contests,
        },
        "last_synced_at": datetime.now(timezone.utc).isoformat(),
    }


async def sync_gfg(username: str, client: httpx.AsyncClient) -> Dict[str, Any]:
    """Fetch solved problems, difficulty split, coding score, and streak from GeeksforGeeks."""
    handle = username.strip()
    sub_resp = await client.post(
        "https://practiceapi.geeksforgeeks.org/api/v1/user/problems/submissions/",
        json={"handle": handle, "requestType": "", "year": "", "month": ""},
        headers={
            "User-Agent": USER_AGENT,
            "Content-Type": "application/json",
            "Referer": f"https://www.geeksforgeeks.org/user/{handle}/",
        },
        timeout=15.0,
    )
    if sub_resp.status_code == 404:
        raise ValueError(f"GeeksforGeeks user '{handle}' was not found.")
    if sub_resp.status_code in (403, 429):
        raise ValueError(
            f"GeeksforGeeks blocked automated lookup (HTTP {sub_resp.status_code}). Use 'Manual' to update stats."
        )
    sub_resp.raise_for_status()
    sub_json = sub_resp.json()
    if sub_json.get("status") != "success":
        raise ValueError(sub_json.get("message") or f"GeeksforGeeks user '{handle}' not found.")

    result = sub_json.get("result") or {}
    school_cnt = len(result.get("School") or {})
    basic_cnt = len(result.get("Basic") or {})
    easy_cnt = len(result.get("Easy") or {})
    medium_cnt = len(result.get("Medium") or {})
    hard_cnt = len(result.get("Hard") or {})
    combined_easy = school_cnt + basic_cnt + easy_cnt
    total_solved = combined_easy + medium_cnt + hard_cnt

    recent_items: List[Dict[str, Any]] = []
    for diff_label, bucket_key in (("Hard", "Hard"), ("Medium", "Medium"), ("Easy", "Easy"), ("Easy", "Basic")):
        bucket = result.get(bucket_key) or {}
        if isinstance(bucket, dict):
            for _pid, item in bucket.items():
                slug = item.get("slug") or ""
                recent_items.append(
                    {
                        "title": item.get("pname") or slug or "GFG Problem",
                        "titleSlug": slug,
                        "difficulty": diff_label,
                        "timestamp": item.get("user_subtime") or "",
                        "url": f"https://www.geeksforgeeks.org/problems/{slug}/1" if slug else "",
                    }
                )
    recent_items.sort(key=lambda x: str(x.get("timestamp") or ""), reverse=True)

    # Also scrape coding score & POTD streak from public profile HTML when available
    coding_score = 0
    pod_streak = 0
    monthly_score = 0
    try:
        prof_resp = await client.get(
            f"https://www.geeksforgeeks.org/user/{handle}/",
            headers={"User-Agent": USER_AGENT},
            follow_redirects=True,
            timeout=15.0,
        )
        if prof_resp.status_code == 200:
            html = prof_resp.text
            sc_m = re.search(r'\\?"score\\?":\s*(\d+)', html)
            ms_m = re.search(r'\\?"monthly_score\\?":\s*(\d+)', html)
            st_m = re.search(r'\\?"pod_solved_longest_streak\\?":\s*(\d+)', html)
            if sc_m:
                coding_score = int(sc_m.group(1))
            if ms_m:
                monthly_score = int(ms_m.group(1))
            if st_m:
                pod_streak = int(st_m.group(1))
    except Exception:
        pass

    if coding_score == 0 and total_solved > 0:
        coding_score = combined_easy * 2 + medium_cnt * 4 + hard_cnt * 8

    return {
        "platform": "gfg",
        "username": handle,
        "status": "synced",
        "status_message": "Live synced via GeeksforGeeks Practice API",
        "total_solved": total_solved,
        "easy_solved": combined_easy,
        "medium_solved": medium_cnt,
        "hard_solved": hard_cnt,
        "rating": coding_score,
        "rank_label": f"Coding Score {coding_score}" if coding_score else f"{total_solved} Solved",
        "badges_count": 1 if pod_streak > 0 else 0,
        "raw_data": {
            "codingScore": coding_score,
            "monthlyScore": monthly_score,
            "podStreak": pod_streak,
            "breakdown": {
                "school": school_cnt,
                "basic": basic_cnt,
                "easy": easy_cnt,
                "medium": medium_cnt,
                "hard": hard_cnt,
            },
            "topics": [],
            "recentSubmissions": recent_items[:12],
        },
        "last_synced_at": datetime.now(timezone.utc).isoformat(),
    }


SYNC_HANDLERS = {
    "leetcode": sync_leetcode,
    "codeforces": sync_codeforces,
    "github": sync_github,
    "hackerrank": sync_hackerrank,
    "codechef": sync_codechef,
    "gfg": sync_gfg,
}
