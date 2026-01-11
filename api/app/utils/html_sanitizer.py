import html
import re
import codecs
from bs4 import BeautifulSoup
from typing import Dict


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
        processed = set()  # Track processed elements to avoid duplicates

        # Process each element in order, but avoid nested duplicates
        for element in soup.find_all(['h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'p', 'ul', 'ol', 'li']):
            # Skip if this element is nested inside another element we'll process
            if element.name in ['p', 'li'] and element.find_parent(['li', 'ul', 'ol']) and element.name == 'p':
                continue  # Skip paragraphs inside list items

            # Skip list items if we'll process the whole list
            if element.name == 'li' and element.find_parent(['ul', 'ol']):
                parent_list = element.find_parent(['ul', 'ol'])
                if id(parent_list) not in processed:
                    # Process the whole list at once
                    list_items = []
                    for li in parent_list.find_all('li', recursive=False):
                        item_text = _extract_text_with_links(li)
                        if item_text.strip():
                            list_items.append(item_text)

                    if list_items:
                        output.extend(list_items)
                        output.append("")  # Add spacing after list

                    processed.add(id(parent_list))
                continue

            # Skip if already processed
            if id(element) in processed:
                continue

            # Process individual elements
            if element.name in ['h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'p']:
                text = _extract_text_with_links(element)
                if text.strip():
                    output.append(text)
                    output.append("")  # Add spacing
                processed.add(id(element))

        # Join and clean up
        result = '\n'.join(output)
        result = re.sub(r'\n{3,}', '\n\n', result)  # Remove excessive newlines
        result = result.strip()

        return result

    except Exception as e:
        # Fallback to basic sanitization
        return sanitize_html_string(html_string)


def _extract_text_with_links(element) -> str:
    """Extract text from element, converting links to markdown format."""
    if not element:
        return ""

    # Simple approach: get all text and then find/replace links
    text_parts = []

    # Process children
    for child in element.children:
        if hasattr(child, 'name') and child.name:
            if child.name == 'a' and child.get('href'):
                # Convert link to markdown format
                link_text = child.get_text(strip=True)
                link_url = child.get('href')
                if link_text and link_url:
                    text_parts.append(f"[{link_text}]({link_url})")
                else:
                    text_parts.append(link_text or link_url or "")
            elif child.name == 'br':
                text_parts.append('\n')
            else:
                # Recursively process other elements
                text_parts.append(_extract_text_with_links(child))
        else:
            # Text node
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

    def get_clean_summary(self, html_string: str) -> Dict[str, any]:
        """Get a structured summary with metadata"""
        try:
            # Decode Unicode escape sequences
            try:
                decoded_unicode = codecs.decode(html_string, 'unicode_escape')
            except (UnicodeDecodeError, Exception):
                try:
                    decoded_unicode = html_string.encode().decode('unicode_escape')
                except:
                    decoded_unicode = html_string

            decoded_string = html.unescape(decoded_unicode)
            soup = BeautifulSoup(decoded_string, 'html.parser')

            # Extract components
            result = {
                'title': '',
                'headings': [],
                'content_sections': {},
                'links': [],
                'clean_text': '',
                'structured_text': ''
            }

            # Get title (first h1)
            first_h1 = soup.find('h1')
            if first_h1:
                result['title'] = first_h1.get_text(strip=True)

            # Get all headings
            for heading in soup.find_all(['h1', 'h2', 'h3']):
                result['headings'].append({
                    'level': int(heading.name[1]),
                    'text': heading.get_text(strip=True)
                })

            # Get links
            for link in soup.find_all('a', href=True):
                result['links'].append({
                    'text': link.get_text(strip=True),
                    'url': link['href']
                })

            # Get structured text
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


# Example usage


if __name__ == "__main__":
    def main():
        sanitizer = HTMLSanitizerAdvanced()

        # Your test string
        test_string = r'\u003Ch1 class=\"heading-node\"\u003E\u003Ca class=\"link\" href=\"http://dev.fun\"\u003E\u003Cstrong\u003Edev.fun\u003C/strong\u003E\u003C/a\u003E\u003Cstrong\u003E On-Chain App Jam ⚡️\u003C/strong\u003E\u003C/h1\u003E\u003Cp class=\"text-node\"\u003EGet ready for the \u003Ca class=\"link\" href=\"http://dev.fun\"\u003Edev.fun\u003C/a\u003E \u003Cem\u003EOn-Chain App Jam\u003C/em\u003E — a global competition where builders from every region push the limits of what’s possible on Solana\u003C/p\u003E\u003Cp class=\"text-node\"\u003EShip the wildest on-chain app. Claim eternal glory.\u003C/p\u003E\u003Cp class=\"text-node\"\u003E\u003Cstrong\u003EAbout \u003C/strong\u003E\u003Ca class=\"link\" href=\"http://dev.fun\"\u003E\u003Cstrong\u003Edev.fun\u003C/strong\u003E\u003C/a\u003E\u003Cbr\u003E\u003Ca class=\"link\" href=\"http://dev.fun\"\u003Edev.fun\u003C/a\u003E allows anyone to build &amp; launch apps or games linked to \u003Ca class=\"link\" href=\"http://pump.fun\"\u003Epump.fun\u003C/a\u003E coins — just by prompting. Apps can be linked to existing coins (e.g. $Buidl, $Rick, $Zala) or a \u003Ca class=\"link\" href=\"http://dev.fun\"\u003Edev.fun\u003C/a\u003E coin that you create yourself.\u003C/p\u003E\u003Cp class=\"text-node\"\u003E\u003Ca class=\"link\" href=\"http://dev.fun\"\u003Edev.fun\u003C/a\u003E is the easiest way to turn your idea into a working app or game.\u003C/p\u003E\u003Ch3 class=\"heading-node\"\u003E\u003Cstrong\u003E👩‍💻 Rules / How to Enter\u003C/strong\u003E\u003C/h3\u003E\u003Cp class=\"text-node\"\u003EYou can submit as many apps as you like\u003C/p\u003E\u003Col class=\"list-node\"\u003E\u003Cli\u003E\u003Cp class=\"text-node\"\u003EBuild your app on \u003Ca class=\"link\" href=\"http://dev.fun\"\u003Edev.fun\u003C/a\u003E directly, or host it elsewhere and link it through a \u003Ca class=\"link\" href=\"http://dev.fun\"\u003Edev.fun\u003C/a\u003E app as your landing page\u003C/p\u003E\u003C/li\u003E\u003Cli\u003E\u003Cp class=\"text-node\"\u003EPost a demo of your app on Twitter/X and tag @devfunpump\u003C/p\u003E\u003C/li\u003E\u003Cli\u003E\u003Cp class=\"text-node\"\u003ESubmit your app on Superteam Earn\u003C/p\u003E\u003Cp class=\"text-node\"\u003E\u003C/p\u003E\u003C/li\u003E\u003C/ol\u003E\u003Cp class=\"text-node\"\u003E\u003Cspan style=\"color: inherit\"\u003E\u003Cstrong\u003ERequirement:\u003C/strong\u003E \u003C/span\u003EEvery app must be live on \u003Ca class=\"link\" href=\"http://dev.fun\"\u003Edev.fun\u003C/a\u003E, built on Solana, and include an on-chain element\u003C/p\u003E\u003Cp class=\"text-node\"\u003E\u003Cspan style=\"color: inherit\"\u003ERead the on-chain app building guide here: \u003C/span\u003E\u003Ca class=\"link\" href=\"https://docs.dev.fun/\"\u003E\u003Cspan style=\"color: inherit\"\u003Ehttps://docs.dev.fun/\u003C/span\u003E\u003C/a\u003E\u003C/p\u003E\u003Ch3 class=\"heading-node\"\u003E\u003Cstrong\u003E🏆 Rewards\u003C/strong\u003E\u003C/h3\u003E\u003Cp class=\"text-node\"\u003EA prize pool of \u003Cstrong\u003E$5,000\u003C/strong\u003E will be distributed to the top 3 apps \u003C/p\u003E\u003Cul class=\"list-node\"\u003E\u003Cli\u003E\u003Cp class=\"text-node\"\u003E🥇 \u003Cstrong\u003EGold\u003C/strong\u003E – $2,500\u003C/p\u003E\u003C/li\u003E\u003Cli\u003E\u003Cp class=\"text-node\"\u003E🥈 \u003Cstrong\u003ESilver\u003C/strong\u003E – $1,500\u003C/p\u003E\u003C/li\u003E\u003Cli\u003E\u003Cp class=\"text-node\"\u003E🥉 \u003Cstrong\u003EBronze\u003C/strong\u003E – $1000\u003C/p\u003E\u003C/li\u003E\u003C/ul\u003E\u003Cp class=\"text-node\"\u003ESponsored by: \u003Ca class=\"link\" href=\"https://x.com/SolanaFndn\" target=\"_blank\" rel=\"noopener noreferrer\"\u003ESolana Foundation\u003C/a\u003E\u003C/p\u003E\u003Ch3 class=\"heading-node\"\u003E\u003Cstrong\u003E🧠 Jury\u003C/strong\u003E\u003C/h3\u003E\u003Cp class=\"text-node\"\u003ESubmissions are judged by:\u003C/p\u003E\u003Cul class=\"list-node\"\u003E\u003Cli\u003E\u003Cp class=\"text-node\"\u003E\u003Ca class=\"link\" href=\"https://x.com/devlordone\" target=\"_blank\" rel=\"noopener noreferrer\"\u003EDevlord\u003C/a\u003E - \u003Ca class=\"link\" href=\"http://dev.fun\"\u003Edev.fun\u003C/a\u003E founder\u003C/p\u003E\u003C/li\u003E\u003Cli\u003E\u003Cp class=\"text-node\"\u003E\u003Ca class=\"link\" href=\"https://x.com/RxbiXyz\" target=\"_blank\" rel=\"noopener noreferrer\"\u003ERxbi\u003C/a\u003E - \u003Ca class=\"link\" href=\"http://dev.fun\"\u003Edev.fun\u003C/a\u003E founder\u003C/p\u003E\u003C/li\u003E\u003C/ul\u003E\u003Ch3 class=\"heading-node\"\u003E\u003Cstrong\u003E🗓 Timeline\u003C/strong\u003E\u003C/h3\u003E\u003Cul class=\"list-node\"\u003E\u003Cli\u003E\u003Cp class=\"text-node\"\u003E\u003Cstrong\u003ESeptember 4th \u003C/strong\u003E– On-Chain App Jam Begins\u003C/p\u003E\u003C/li\u003E\u003Cli\u003E\u003Cp class=\"text-node\"\u003E\u003Cstrong\u003ESeptember 14th \u003C/strong\u003E– On-Chain App Jam Ends\u003C/p\u003E\u003C/li\u003E\u003C/ul\u003E\u003Ch3 class=\"heading-node\"\u003E\u003Cstrong\u003E🔗 Links\u003C/strong\u003E\u003C/h3\u003E\u003Cp class=\"text-node\"\u003E\u003Cstrong\u003EOfficial \u003C/strong\u003E\u003Ca class=\"link\" href=\"http://dev.fun\"\u003E\u003Cstrong\u003Edev.fun\u003C/strong\u003E\u003C/a\u003E\u003Cstrong\u003E Links:\u003C/strong\u003E\u003C/p\u003E\u003Cul class=\"list-node\"\u003E\u003Cli\u003E\u003Cp class=\"text-node\"\u003E\u003Ca class=\"link\" href=\"https://x.com/devfunpump\" target=\"_blank\" rel=\"noopener noreferrer\"\u003EX / Twitter\u003C/a\u003E\u003C/p\u003E\u003C/li\u003E\u003Cli\u003E\u003Cp class=\"text-node\"\u003E\u003Ca class=\"link\" href=\"https://x.com/i/communities/1904335243198578893\" target=\"_blank\" rel=\"noopener noreferrer\"\u003EX Community\u003C/a\u003E\u003C/p\u003E\u003C/li\u003E\u003Cli\u003E\u003Cp class=\"text-node\"\u003E\u003Ca class=\"link\" href=\"https://t.me/devdotfunpump\" target=\"_blank\" rel=\"noopener noreferrer\"\u003ETelegram\u003C/a\u003E\u003C/p\u003E\u003C/li\u003E\u003C/ul\u003E\u003Cp class=\"text-node\"\u003E\u003Cstrong\u003EUseful links / resources:\u003C/strong\u003E\u003C/p\u003E\u003Cul class=\"list-node\"\u003E\u003Cli\u003E\u003Cp class=\"text-node\"\u003E\u003Ca class=\"link\" href=\"https://docs.dev.fun/\" target=\"_blank\"\u003EDocs\u003C/a\u003E\u003C/p\u003E\u003C/li\u003E\u003Cli\u003E\u003Cp class=\"text-node\"\u003E\u003Ca class=\"link\" href=\"https://x.com/devfunpump/status/1888325965773676785\" target=\"_blank\" rel=\"noopener noreferrer\"\u003EApp &amp; Coin relationship explained\u003C/a\u003E\u003C/p\u003E\u003C/li\u003E\u003Cli\u003E\u003Cp class=\"text-node\"\u003E\u003Ca class=\"link\" href=\"https://x.com/devfunpump/status/1900779080162689093\" target=\"_blank\" rel=\"noopener noreferrer\"\u003ETipps\u003C/a\u003E\u003C/p\u003E\u003C/li\u003E\u003C/ul\u003E'

        print("\n=== IMPROVED STRUCTURED OUTPUT ===")
        structured = sanitizer.sanitize_with_structure(test_string)
        print(structured)

    main()
