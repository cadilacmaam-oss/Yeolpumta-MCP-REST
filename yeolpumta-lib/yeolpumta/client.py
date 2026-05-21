"""
Core client for the Yeolpumta (열품타) JSON-RPC 2.0 REST API.

This module provides a zero-dependency Python wrapper around all six
Yeolpumta MCP tool endpoints.

Usage::

    from yeolpumta import YeolpumtaClient

    client = YeolpumtaClient(user_key="Y-xxxxxxx")
    profile = client.me_all()
    print(profile["profile"]["nickname"])
"""

import json
import os
import urllib.request
import urllib.error
from typing import Any, Dict, Optional

# Default configuration
DEFAULT_BASE_URL = "https://yeolpumta.com/ai/mcp/"
DEFAULT_USER_KEY = ""


class YeolpumtaClient:
    """Client for interacting with the Yeolpumta JSON-RPC API.

    The Yeolpumta API uses JSON-RPC 2.0 over HTTP POST with a ``user_key``
    query parameter for authentication.

    Args:
        user_key: The user key for authentication.  Falls back to the
            ``YPT_USER_KEY`` environment variable, then to a built-in
            development key.
        base_url: The base URL of the MCP endpoint (rarely needs changing).
    """

    def __init__(
        self,
        user_key: Optional[str] = None,
        base_url: str = DEFAULT_BASE_URL,
    ):
        self.user_key = user_key or os.environ.get("YPT_USER_KEY") or DEFAULT_USER_KEY
        self.base_url = base_url.rstrip("/")

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _get_api_url(self) -> str:
        """Construct the full API URL including the user key."""
        return f"{self.base_url}/?user_key={self.user_key}"

    def _call_api(self, tool_name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """Make a JSON-RPC 2.0 call to the Yeolpumta MCP endpoint.

        Args:
            tool_name: The name of the tool to invoke.
            arguments: The argument parameters for the tool.

        Returns:
            The parsed result content as a dictionary.

        Raises:
            RuntimeError: On API-level, tool-level, or network errors.
        """
        payload = {
            "jsonrpc": "2.0",
            "method": "tools/call",
            "params": {
                "name": tool_name,
                "arguments": {k: v for k, v in arguments.items() if v is not None},
            },
            "id": 1,
        }

        req_data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            self._get_api_url(),
            data=req_data,
            headers={"Content-Type": "application/json"},
        )

        try:
            with urllib.request.urlopen(req) as response:
                raw_response = response.read().decode("utf-8")
                res_json = json.loads(raw_response)

                # Check for top-level JSON-RPC error
                if "error" in res_json:
                    err = res_json["error"]
                    raise RuntimeError(
                        f"API Error ({err.get('code')}): {err.get('message')}"
                    )

                result = res_json.get("result", {})

                # Check if tool execution resulted in an error
                if result.get("isError", False):
                    content_list = result.get("content", [])
                    err_msg = (
                        content_list[0].get("text", "Unknown tool error")
                        if content_list
                        else "Unknown tool error"
                    )
                    raise RuntimeError(f"Tool Execution Error: {err_msg}")

                # Extract content
                content_list = result.get("content", [])
                if not content_list:
                    raise RuntimeError("No content returned from tool execution")

                # The text is double-encoded JSON, so we parse it
                content_text = content_list[0].get("text", "")
                try:
                    return json.loads(content_text)
                except json.JSONDecodeError:
                    # If it's not JSON, return as raw string wrapped in dict
                    return {"raw_text": content_text}

        except urllib.error.HTTPError as e:
            try:
                err_content = e.read().decode("utf-8")
                err_json = json.loads(err_content)
                if "error" in err_json:
                    raise RuntimeError(
                        f"HTTP {e.code}: {err_json['error'].get('message')}"
                    )
            except Exception:
                pass
            raise RuntimeError(f"HTTP Connection Error ({e.code}): {e.reason}")
        except urllib.error.URLError as e:
            raise RuntimeError(f"Network Connection Error: {e.reason}")

    # ------------------------------------------------------------------
    # Public tool methods
    # ------------------------------------------------------------------

    def me_all(
        self,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Get all personal data: profile, grades, study summary, todos,
        challenges, d-days, ranking, realtime, groups, school.

        Args:
            start_date: Start date (``YYYY-MM-DD``).  Defaults to today.
            end_date: End date (``YYYY-MM-DD``).  Defaults to today.
        """
        return self._call_api(
            "me_all", {"start_date": start_date, "end_date": end_date}
        )

    def study_trend(
        self,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Get study summary: total minutes, subjects, daily avg, break time.

        Weekly/monthly aggregation is automatically included for longer
        date ranges.

        Args:
            start_date: Start date (``YYYY-MM-DD``).  Defaults to today.
            end_date: End date (``YYYY-MM-DD``).  Defaults to today.
        """
        return self._call_api(
            "study_trend", {"start_date": start_date, "end_date": end_date}
        )

    def study_full_timelines(
        self,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Get session-by-session study/break timeline with start/end times
        and subjects.

        Args:
            start_date: Start date (``YYYY-MM-DD``).  Defaults to today.
            end_date: End date (``YYYY-MM-DD``).  Defaults to ``start_date``.
        """
        return self._call_api(
            "study_full_timelines",
            {"start_date": start_date, "end_date": end_date},
        )

    def groups_all(
        self,
        group_id: int,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        weekdays: Optional[str] = None,
        time_frame: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Get group member leaderboard and challenge results.

        Args:
            group_id: Group ID (required).
            start_date: Start date (``YYYY-MM-DD``).
            end_date: End date (``YYYY-MM-DD``).
            weekdays: Weekday filter, e.g. ``'sat,sun'``.
            time_frame: Split by ``'week'`` or ``'month'``.
        """
        return self._call_api(
            "groups_all",
            {
                "group_id": group_id,
                "start_date": start_date,
                "end_date": end_date,
                "weekdays": weekdays,
                "time_frame": time_frame,
            },
        )

    def schools_schedule(
        self,
        school_id: int,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Get school timetable and meal schedule.

        Args:
            school_id: School ID (required).
            start_date: Start date (``YYYY-MM-DD``).
            end_date: End date (``YYYY-MM-DD``).
        """
        return self._call_api(
            "schools_schedule",
            {
                "school_id": school_id,
                "start_date": start_date,
                "end_date": end_date,
            },
        )

    def schools(
        self,
        q: Optional[str] = None,
        school_id: Optional[int] = None,
        ranking_type: Optional[str] = None,
        metric: Optional[str] = None,
        location: Optional[str] = None,
        city: Optional[str] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        grade: Optional[str] = None,
        school_type: Optional[str] = None,
        page: Optional[int] = None,
    ) -> Dict[str, Any]:
        """Search schools, compare study-time rankings, and view specific
        school stats.

        Args:
            q: School name search query (min 2 chars).
            school_id: School ID to get rankings for.
            ranking_type: Ranking scope (``'country'``, ``'province'``,
                ``'city'``).
            metric: Ranking metric (``'study'``, ``'attendance'``, ``'cam'``).
            location: Province name.
            city: City name.
            start_date: Start date for trend.
            end_date: End date for trend.
            grade: Grade filter (``'1'``, ``'2'``, ``'3'``).
            school_type: School type filter.
            page: Page number (default 1).
        """
        return self._call_api(
            "schools",
            {
                "q": q,
                "school_id": school_id,
                "ranking_type": ranking_type,
                "metric": metric,
                "location": location,
                "city": city,
                "start_date": start_date,
                "end_date": end_date,
                "grade": grade,
                "school_type": school_type,
                "page": page,
            },
        )
