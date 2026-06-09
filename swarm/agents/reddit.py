from __future__ import annotations

from swarm.agents.base import BaseAgent, DemoSignals
from swarm.models import RawSignal, ResearchConfig, Source


class RedditAgent(BaseAgent):
    name = "reddit"

    def collect(self, config: ResearchConfig, run_id: str) -> list[RawSignal]:
        if self.settings.use_demo_mode() or not (
            self.settings.reddit_client_id and self.settings.reddit_client_secret
        ):
            return [s for s in DemoSignals.all() if s.source == Source.REDDIT]

        import praw

        reddit = praw.Reddit(
            client_id=self.settings.reddit_client_id,
            client_secret=self.settings.reddit_client_secret,
            user_agent=self.settings.reddit_user_agent,
        )
        signals: list[RawSignal] = []
        pain_keywords = ("wish", "frustrat", "hate", "expensive", "alternative", "looking for", "need a")

        for sub_name in config.subreddits:
            subreddit = reddit.subreddit(sub_name)
            for submission in subreddit.hot(limit=25):
                text = f"{submission.title} {getattr(submission, 'selftext', '')}".lower()
                if not any(kw in text for kw in pain_keywords):
                    continue
                signals.append(
                    RawSignal(
                        text=submission.title,
                        source=Source.REDDIT,
                        url=f"https://reddit.com{submission.permalink}",
                        engagement=submission.score,
                    )
                )
        return signals
