from datetime import timezone
import asyncio
import os
import uuid
import logging
from litellm.integrations.custom_logger import CustomLogger
from traces import send, event


class Summary(CustomLogger):
    async def record(self, status, start, end):
        if os.getenv("LANGFUSE_ENABLED") != "true":
            return
        trace = uuid.uuid4().hex
        events = [
            event("trace-create", id=trace, name="gateway." + status),
            event(
                "generation-create",
                id=uuid.uuid4().hex[:16],
                traceId=trace,
                name="completion",
                startTime=start.astimezone(timezone.utc).isoformat(),
                endTime=end.astimezone(timezone.utc).isoformat(),
                level="DEFAULT" if status == "success" else "ERROR",
            ),
        ]
        try:
            await asyncio.to_thread(
                send, "http://langfuse-web:3000", os.environ, events
            )
        except (OSError, ValueError):
            logging.warning("Langfuse delivery failed")

    async def async_log_success_event(self, kwargs, response_obj, start_time, end_time):
        await self.record("success", start_time, end_time)

    async def async_log_failure_event(self, kwargs, response_obj, start_time, end_time):
        await self.record("error", start_time, end_time)


handler = Summary()
