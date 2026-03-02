"""Hashnode GraphQL API 클라이언트"""

import requests
from typing import Optional
from loguru import logger

from src.models.post import Post, PostVisibility


CREATE_POST_MUTATION = """
mutation PublishPost($input: PublishPostInput!) {
  publishPost(input: $input) {
    post {
      id
      title
      url
      publishedAt
    }
  }
}
"""

GET_PUBLICATION_QUERY = """
query GetPublication($host: String!) {
  publication(host: $host) {
    id
    title
    url
  }
}
"""

ME_QUERY = """
query Me {
  me {
    publications(first: 10) {
      edges {
        node {
          id
          title
          url
        }
      }
    }
  }
}
"""


class HashnodeClient:
    """Hashnode GraphQL API 클라이언트"""

    def __init__(self, api_key: str, publication_id: str, api_url: str = "https://gql.hashnode.com"):
        self.api_key = api_key
        self.publication_id = publication_id
        self.api_url = api_url

    @property
    def _headers(self) -> dict:
        return {
            "Content-Type": "application/json",
            "Authorization": self.api_key,
        }

    def _execute(self, query: str, variables: dict = None) -> dict:
        """GraphQL 쿼리 실행"""
        payload = {"query": query}
        if variables:
            payload["variables"] = variables

        resp = requests.post(
            self.api_url,
            json=payload,
            headers=self._headers,
            timeout=30,
        )
        resp.raise_for_status()
        data = resp.json()

        if "errors" in data:
            errors = data["errors"]
            raise ValueError(f"GraphQL 오류: {errors}")

        return data.get("data", {})

    def is_configured(self) -> bool:
        """API 키와 publication ID가 설정되어 있는지 확인"""
        return bool(self.api_key and self.publication_id)

    def get_my_publications(self) -> list:
        """내 Publication 목록 조회"""
        try:
            data = self._execute(ME_QUERY)
            edges = data.get("me", {}).get("publications", {}).get("edges", [])
            return [
                {
                    "id": e["node"]["id"],
                    "title": e["node"]["title"],
                    "url": e["node"]["url"],
                }
                for e in edges
            ]
        except Exception as e:
            logger.error(f"Publication 목록 조회 실패: {e}")
            return []

    def publish(self, post: Post) -> Post:
        """포스트 게시 (draft 또는 public)"""
        if not self.is_configured():
            raise ValueError("Hashnode API 키와 Publication ID를 설정해주세요.")

        is_draft = post.visibility == PostVisibility.DRAFT

        variables = {
            "input": {
                "title": post.title,
                "contentMarkdown": post.content,
                "tags": [{"slug": t, "name": t} for t in post.tags],
                "publicationId": self.publication_id,
                "publishedAt": None if is_draft else "now",
            }
        }

        if is_draft:
            variables["input"]["disableComments"] = False

        logger.info(f"Hashnode 게시 시작: {post.title} (draft={is_draft})")

        try:
            data = self._execute(CREATE_POST_MUTATION, variables)
            published = data.get("publishPost", {}).get("post", {})

            post.post_id = published.get("id")
            post.post_url = published.get("url")
            post.published_at = published.get("publishedAt")

            logger.info(f"게시 완료: {post.post_url}")
            return post
        except Exception as e:
            logger.error(f"Hashnode 게시 실패: {e}")
            raise

    def test_connection(self) -> bool:
        """API 연결 테스트"""
        try:
            self._execute(ME_QUERY)
            return True
        except Exception as e:
            logger.warning(f"Hashnode 연결 실패: {e}")
            return False
