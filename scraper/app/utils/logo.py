def get_favicon_url(domain: str) -> str:
    """
    Get the favicon URL for a given domain using DuckDuckGo's favicon service.
    
    Args:
        domain: The domain name (e.g., 'google.com')
        
    Returns:
        The DuckDuckGo favicon URL
    """
    if not domain:
        return ""
    
    # Remove protocol and path if present to get just the domain
    clean_domain = domain.replace("https://", "").replace("http://", "").split("/")[0].split("?")[0]
    
    return f"https://icons.duckduckgo.com/ip2/{clean_domain}.ico"
