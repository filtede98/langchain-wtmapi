"""WTM API Document Loader for LangChain.

Convert any webpage to clean Markdown using the WTM API (https://wtmapi.com).
"""

from __future__ import annotations

import urllib.request
import json
from typing import Iterator, Optional

from langchain_core.document_loaders import BaseLoader
from langchain_core.documents import Document


class WTMApiLoader(BaseLoader):
    """Load web pages as Markdown documents using the WTM API.

    WTM API converts any webpage to structured Markdown, preserving
    headings, tables, code blocks, links, and images.

    Setup:
        Sign up at https://wtmapi.com to get a free API key (50 calls/month).

        .. code-block:: bash

            pip install langchain-wtmapi

    Instantiate:
        .. code-block:: python

            from langchain_wtmapi import WTMApiLoader

            loader = WTMApiLoader(
                urls=["https://en.wikipedia.org/wiki/Mars"],
                api_key="wtm_your_api_key",
            )

    Load:
        .. code-block:: python

            docs = loader.load()
            print(docs[0].page_content[:200])
            print(docs[0].metadata)

    Lazy load:
        .. code-block:: python

            for doc in loader.lazy_load():
                print(doc.metadata["source"])
    """

    urls: list[str]
    """List of URLs to convert."""

    api_key: str
    """WTM API key. Get one free at https://wtmapi.com"""

    api_url: str = "https://wtmapi.com/api/v1/convert"
    """WTM API endpoint URL."""

    include_links: bool = True
    """Whether to include links in the Markdown output."""

    include_images: bool = True
    """Whether to include images in the Markdown output."""

    def __init__(
        self,
        urls: list[str],
        api_key: str,
        api_url: str = "https://wtmapi.com/api/v1/convert",
        include_links: bool = True,
        include_images: bool = True,
    ) -> None:
        self.urls = urls
        self.api_key = api_key
        self.api_url = api_url
        self.include_links = include_links
        self.include_images = include_images

    def lazy_load(self) -> Iterator[Document]:
        """Lazy load documents from URLs via WTM API.

        Yields:
            Document: A document with Markdown content and metadata.
        """
        for url in self.urls:
            try:
                doc = self._convert_url(url)
                if doc:
                    yield doc
            except Exception as e:
                yield Document(
                    page_content="",
                    metadata={
                        "source": url,
                        "error": str(e),
                    },
                )

    def _convert_url(self, url: str) -> Optional[Document]:
        """Convert a single URL to a Document via the WTM API."""
        payload = json.dumps({
            "url": url,
            "include_links": self.include_links,
            "include_images": self.include_images,
        }).encode("utf-8")

        req = urllib.request.Request(
            self.api_url,
            data=payload,
            headers={
                "Content-Type": "application/json",
                "x-api-key": self.api_key,
            },
            method="POST",
        )

        with urllib.request.urlopen(req, timeout=30) as resp:
            data = json.loads(resp.read().decode("utf-8"))

        if not data.get("success"):
            error = data.get("error", "Unknown error")
            raise ValueError(f"WTM API error: {error}")

        result = data["data"]
        return Document(
            page_content=result["markdown"],
            metadata={
                "source": url,
                "length": result.get("length", 0),
                "response_time_ms": data.get("meta", {}).get("response_time_ms"),
                "usage_used": result.get("usage", {}).get("used"),
                "usage_limit": result.get("usage", {}).get("limit"),
                "plan": result.get("usage", {}).get("plan"),
            },
        )
