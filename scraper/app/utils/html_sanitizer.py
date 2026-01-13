import html
import re
import codecs
from bs4 import BeautifulSoup, Tag
from typing import Dict, Any


def sanitize_html_string(html_string: str) -> str:
    """Simple HTML sanitizer that converts HTML to clean readable text."""
    if not html_string or not html_string.strip():
        return ""

    try:
        # Decode Unicode escape sequences
        try:
            decoded_unicode = codecs.decode(html_string, 'unicode_escape')
        except (UnicodeDecodeError, Exception):
            try:
                decoded_unicode = html_string.encode().decode('unicode_escape')
            except:
                decoded_unicode = html_string

        # Decode HTML entities
        decoded_string = html.unescape(decoded_unicode)

        # Remove HTML tags
        clean_text = re.sub(r'<[^>]+>', '', decoded_string)

        # Clean up whitespace
        clean_text = re.sub(r'\s+', ' ', clean_text).strip()
        clean_text = re.sub(r'\s+([.,!?;:])', r'\1', clean_text)

        return clean_text

    except Exception as e:
        return html_string


def sanitize_with_structure_and_links(html_string: str) -> str:
    """Extract HTML content with proper structure and markdown-style links."""
    if not html_string or not html_string.strip():
        return ""

    try:
        # Decode Unicode escape sequences
        try:
            decoded_unicode = codecs.decode(html_string, 'unicode_escape')
        except (UnicodeDecodeError, Exception):
            try:
                decoded_unicode = html_string.encode().decode('unicode_escape')
            except:
                decoded_unicode = html_string

        # Decode HTML entities
        decoded_string = html.unescape(decoded_unicode)

        # Parse with BeautifulSoup
        soup = BeautifulSoup(decoded_string, 'html.parser')

        output = []
        processed: set[int] = set()

        for element in soup.find_all(['h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'p', 'ul', 'ol', 'li']):
            if not isinstance(element, Tag):
                continue
            if element.name in ['p', 'li'] and element.find_parent(['li', 'ul', 'ol']) and element.name == 'p':
                continue

            if element.name == 'li' and element.find_parent(['ul', 'ol']):
                parent_list = element.find_parent(['ul', 'ol'])
                if parent_list is not None and isinstance(parent_list, Tag) and id(parent_list) not in processed:
                    list_items = []
                    for li in parent_list.find_all('li', recursive=False):
                        item_text = _extract_text_with_links(li)
                        if item_text.strip():
                            list_items.append(item_text)

                    if list_items:
                        output.extend(list_items)
                        output.append("")

                    processed.add(id(parent_list))
                continue

            if id(element) in processed:
                continue

            if element.name in ['h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'p']:
                text = _extract_text_with_links(element)
                if text.strip():
                    output.append(text)
                    output.append("")
                processed.add(id(element))

        result = '\n'.join(output)
        result = re.sub(r'\n{3,}', '\n\n', result)
        result = result.strip()

        return result

    except Exception as e:
        return sanitize_html_string(html_string)


def _extract_text_with_links(element) -> str:
    """Extract text from element, converting links to markdown format."""
    if not element:
        return ""

    text_parts = []

    for child in element.children:
        if hasattr(child, 'name') and child.name:
            if child.name == 'a' and child.get('href'):
                link_text = child.get_text(strip=True)
                link_url = child.get('href')
                if link_text and link_url:
                    text_parts.append(f"[{link_text}]({link_url})")
                else:
                    text_parts.append(link_text or link_url or "")
            elif child.name == 'br':
                text_parts.append('\n')
            else:
                text_parts.append(_extract_text_with_links(child))
        else:
            text_parts.append(str(child).strip())

    return ' '.join(part for part in text_parts if part.strip())


class HTMLSanitizerAdvanced:
    def sanitize_html_string(self, html_string: str) -> str:
        """Basic sanitization - same as standalone function."""
        return sanitize_html_string(html_string)

    def sanitize_with_structure(self, html_string: str, preserve_structure: bool = True) -> str:
        """Enhanced version that preserves document structure with proper link formatting."""
        if preserve_structure:
            return sanitize_with_structure_and_links(html_string)
        else:
            return self.sanitize_html_string(html_string)

    def get_clean_summary(self, html_string: str) -> Dict[str, Any]:
        """Get a structured summary with metadata"""
        try:
            try:
                decoded_unicode = codecs.decode(html_string, 'unicode_escape')
            except (UnicodeDecodeError, Exception):
                try:
                    decoded_unicode = html_string.encode().decode('unicode_escape')
                except:
                    decoded_unicode = html_string

            decoded_string = html.unescape(decoded_unicode)
            soup = BeautifulSoup(decoded_string, 'html.parser')

            result = {
                'title': '',
                'headings': [],
                'content_sections': {},
                'links': [],
                'clean_text': '',
                'structured_text': ''
            }

            first_h1 = soup.find('h1')
            if first_h1 and isinstance(first_h1, Tag):
                result['title'] = first_h1.get_text(strip=True)

            for heading in soup.find_all(['h1', 'h2', 'h3']):
                if isinstance(heading, Tag) and heading.name:
                    result['headings'].append({
                        'level': int(heading.name[1]),
                        'text': heading.get_text(strip=True)
                    })

            for link in soup.find_all('a', href=True):
                if isinstance(link, Tag):
                    result['links'].append({
                        'text': link.get_text(strip=True),
                        'url': str(link.get('href', ''))
                    })

            result['structured_text'] = self.sanitize_with_structure(
                html_string, preserve_structure=True)
            result['clean_text'] = self.sanitize_html_string(html_string)

            return result

        except Exception as e:
            return {
                'title': '',
                'headings': [],
                'content_sections': {},
                'links': [],
                'clean_text': self.sanitize_html_string(html_string),
                'structured_text': self.sanitize_html_string(html_string)
            }
