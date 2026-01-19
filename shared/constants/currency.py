"""
Currency-related constants for formatting and conversion.
"""

# Currency symbols mapping
CURRENCY_SYMBOLS = {
    # Major fiat currencies
    "USD": "$",       # US Dollar
    "INR": "₹",       # Indian Rupee
    "EUR": "€",       # Euro
    "GBP": "£",       # British Pound
    "JPY": "¥",       # Japanese Yen
    "AUD": "A$",      # Australian Dollar
    "CAD": "C$",      # Canadian Dollar
    "SGD": "S$",      # Singapore Dollar
    "CNY": "¥",       # Chinese Yuan Renminbi
    "BRL": "R$",      # Brazilian Real
    "MXN": "MX$",     # Mexican Peso
    "KRW": "₩",       # South Korean Won
    "CHF": "CHF",     # Swiss Franc
    "NZD": "NZ$",     # New Zealand Dollar
    "HKD": "HK$",     # Hong Kong Dollar
    "SEK": "kr",      # Swedish Krona
    "NOK": "kr",      # Norwegian Krone
    "DKK": "kr",      # Danish Krone
    "ZAR": "R",       # South African Rand
    "AED": "د.إ",      # UAE Dirham
    "SAR": "﷼",       # Saudi Riyal
    "THB": "฿",       # Thai Baht
    "IDR": "Rp",      # Indonesian Rupiah
    "MYR": "RM",      # Malaysian Ringgit
    "PHP": "₱",       # Philippine Peso
    "VND": "₫",       # Vietnamese Dong
    "PLN": "zł",      # Polish Zloty
    "TRY": "₺",       # Turkish Lira
    "CZK": "Kč",      # Czech Koruna
    "HUF": "Ft",      # Hungarian Forint
    "ILS": "₪",       # Israeli New Shekel
    "CLP": "$",       # Chilean Peso

    # Additional fiat currencies by country from COUNTRY_CODE_MAP (ISO 4217 recommended)
    "AFN": "؋",       # Afghanistan Afghani
    "ALL": "L",       # Albanian Lek
    "DZD": "دج",      # Algerian Dinar
    "AOA": "Kz",      # Angolan Kwanza
    "ARS": "$",       # Argentine Peso
    "AMD": "֏",       # Armenian Dram
    "AWG": "ƒ",       # Aruban Florin
    "AZN": "₼",       # Azerbaijani Manat
    "BSD": "B$",      # Bahamian Dollar
    "BHD": ".د.ب",     # Bahraini Dinar
    "BDT": "৳",       # Bangladeshi Taka
    "BBD": "Bds$",    # Barbados Dollar
    "BYN": "Br",      # Belarusian Ruble
    "BZD": "BZ$",     # Belize Dollar
    "BMD": "$",       # Bermudian Dollar
    "BIF": "FBu",     # Burundian Franc
    "BAM": "KM",      # Bosnia and Herzegovina Convertible Mark
    "BWP": "P",       # Botswana Pula
    "BND": "B$",      # Brunei Dollar
    "BGN": "лв",      # Bulgarian Lev
    "XOF": "CFA",     # West African CFA franc
    "XAF": "CFA",     # Central African CFA franc
    "XCD": "EC$",     # East Caribbean Dollar
    "KHR": "៛",       # Cambodian Riel
    "CVE": "$",       # Cape Verdean Escudo
    "KYD": "CI$",     # Cayman Islands Dollar
    "KMF": "CF",      # Comorian Franc
    "CDF": "FC",      # Congolese Franc
    "CRC": "₡",       # Costa Rican Colón
    "HRK": "kn",      # Croatian Kuna (now EUR, but legacy)
    "CUC": "$",       # Cuban Convertible Peso
    "CUP": "$",       # Cuban Peso
    "DJF": "Fdj",     # Djiboutian Franc
    "DOP": "RD$",     # Dominican Peso
    "EGP": "£",       # Egyptian Pound
    "SVC": "$",       # Salvadoran Colón
    "ERN": "Nkf",     # Eritrean Nakfa
    "ETB": "Br",      # Ethiopian Birr
    "FJD": "$",       # Fijian Dollar
    "GMD": "D",       # Gambian Dalasi
    "GEL": "₾",       # Georgian Lari
    "GHS": "₵",       # Ghanaian Cedi
    "GIP": "£",       # Gibraltar Pound
    "GTQ": "Q",       # Guatemalan Quetzal
    "GNF": "FG",      # Guinean Franc
    "GYD": "$",       # Guyanese Dollar
    "HTG": "G",       # Haitian Gourde
    "HNL": "L",       # Honduran Lempira
    "ISK": "kr",      # Icelandic Króna
    "IQD": "ع.د",      # Iraqi Dinar
    "JMD": "J$",      # Jamaican Dollar
    "JOD": "د.ا",      # Jordanian Dinar
    "KZT": "₸",       # Kazakhstani Tenge
    "KES": "KSh",     # Kenyan Shilling
    "KGS": "сом",     # Kyrgyzstani Som
    "LAK": "₭",       # Lao Kip
    "LBP": "ل.ل",      # Lebanese Pound
    "LSL": "L",       # Lesotho Loti
    "LRD": "L$",      # Liberian Dollar
    "LYD": "ل.د",      # Libyan Dinar
    "MOP": "MOP$",    # Macanese Pataca
    "MKD": "ден",     # Macedonian Denar
    "MGA": "Ar",      # Malagasy Ariary
    "MWK": "MK",      # Malawian Kwacha
    "MVR": "Rf",      # Maldivian Rufiyaa
    "MRU": "UM",      # Mauritanian Ouguiya
    "MUR": "₨",       # Mauritian Rupee
    "MDL": "L",       # Moldovan Leu
    "MNT": "₮",       # Mongolian Tögrög
    "MAD": "د.م.",     # Moroccan Dirham
    "MZN": "MT",      # Mozambican Metical
    "MMK": "K",       # Myanmar Kyat
    "NAD": "N$",      # Namibian Dollar
    "NPR": "₨",       # Nepalese Rupee
    "ANG": "ƒ",       # Netherlands Antillean Guilder
    "TWD": "NT$",     # New Taiwan Dollar
    "NIO": "C$",      # Nicaraguan Córdoba
    "NGN": "₦",       # Nigerian Naira
    "OMR": "ر.ع.",     # Omani Rial
    "PKR": "₨",       # Pakistani Rupee
    "PGK": "K",       # Papua New Guinean Kina
    "PYG": "₲",       # Paraguayan Guarani
    "PEN": "S/",      # Peruvian Sol
    "QAR": "ر.ق",      # Qatari Riyal
    "RON": "lei",     # Romanian Leu
    "RUB": "₽",       # Russian Ruble
    "RWF": "FRw",     # Rwandan Franc
    "SHP": "£",       # Saint Helena Pound
    "WST": "WS$",     # Samoan Tala
    "STN": "Db",      # São Tomé and Príncipe Dobra
    "RSD": "дин.",     # Serbian Dinar
    "SCR": "₨",       # Seychellois Rupee
    "SLL": "Le",      # Sierra Leonean Leone
    "SGD": "S$",      # Singapore Dollar (already above)
    "SOS": "Sh",      # Somali Shilling
    "SSP": "£",       # South Sudanese Pound
    "SDG": "£",       # Sudanese Pound
    "SRD": "$",       # Surinamese Dollar
    "SZL": "E",       # Swazi Lilangeni
    "SYP": "£",       # Syrian Pound
    "TJS": "ЅM",      # Tajikistani Somoni
    "TZS": "Sh",      # Tanzanian Shilling
    "TOP": "T$",      # Tongan Paʻanga
    "TTD": "TT$",     # Trinidad and Tobago Dollar
    "TND": "د.ت",      # Tunisian Dinar
    "UGX": "USh",     # Ugandan Shilling
    "UAH": "₴",       # Ukrainian Hryvnia
    "UYU": "$U",      # Uruguayan Peso
    "UZS": "so'm",    # Uzbekistan Som
    "VUV": "VT",      # Vanuatu Vatu
    "VES": "Bs.S",    # Venezuelan Bolívar Soberano
    "YER": "﷼",       # Yemeni Rial
    "ZMW": "ZK",      # Zambian Kwacha
    "ZWL": "$",       # Zimbabwean dollar

    # Add more currencies or override as needed for specific country needs
}

# Supported fiat currencies
SUPPORTED_FIAT_CURRENCIES = [
    # Major fiat currencies
    "USD", "INR", "EUR", "GBP", "JPY", "AUD", "CAD", "SGD",
    "CNY", "BRL", "MXN", "KRW", "CHF", "NZD", "HKD", "SEK",
    "NOK", "DKK", "ZAR", "AED", "SAR", "THB", "IDR", "MYR",
    "PHP", "VND", "PLN", "TRY", "CZK", "HUF", "ILS", "CLP",
    # Additional fiat currencies
    "AFN", "ALL", "DZD", "AOA", "ARS", "AMD", "AWG", "AZN", "BSD",
    "BHD", "BDT", "BBD", "BYN", "BZD", "BMD", "BWP", "BOB", "BAM",
    "BND", "BGN", "BIF", "KHR", "CVE", "XAF", "XOF", "XPF", "KYD",
    "KMF", "CDF", "CRC", "HRK", "CUC", "CUP", "DJF", "DOP", "EGP",
    "ERN", "ETB", "FJD", "GMD", "GEL", "GHS", "GIP", "GTQ", "GNF",
    "GYD", "HTG", "HNL", "ISK", "IQD", "JMD", "JOD", "KZT", "KES",
    "KWD", "KGS", "LAK", "LBP", "LSL", "LRD", "LYD", "MOP", "MKD",
    "MGA", "MWK", "MVR", "MRU", "MUR", "XUA", "MDL", "MNT", "MAD",
    "MZN", "MMK", "NAD", "NPR", "ANG", "TWD", "NIO", "NGN", "OMR",
    "PKR", "PGK", "PYG", "PEN", "QAR", "RON", "RUB", "RWF", "SHP",
    "WST", "STN", "RSD", "SCR", "SLL", "SOS", "SSP", "SDG", "SRD",
    "SZL", "SYP", "TJS", "TZS", "TOP", "TTD", "TND", "UGX", "UAH",
    "UYU", "UZS", "VUV", "VES", "YER", "ZMW", "ZWL"
]

# Supported crypto currencies
SUPPORTED_CRYPTO_CURRENCIES = [
    "BTC", "ETH", "SOL", "USDC", "USDT", "USDS", "BNB", "ADA", 
    "DOT", "AVAX", "MATIC", "LINK", "UNI", "AAVE", "BONK", 
    "JITOSL", "BSOL", "MSOL", "XRP", "LTC", "BCH", "DOGE", 
    "SHIB", "ATOM", "FTM", "ALGO", "XTZ", "NEAR", "MANA",
    "SAND", "AXS", "ENJ", "CHZ", "BAT", "ZRX", "COMP", "MKR"
]

# Country to Currency Mapping
COUNTRY_TO_CURRENCY = {
    # Africa
    "algeria": "DZD",
    "angola": "AOA",
    "benin": "XOF",
    "botswana": "BWP",
    "burkina faso": "XOF",
    "burundi": "BIF",
    "cape verde": "CVE",
    "cameroon": "XAF",
    "central african republic": "XAF",
    "chad": "XAF",
    "comoros": "KMF",
    "congo": "XAF",
    "republic of the congo": "XAF",
    "congo-brazzaville": "XAF",
    "congo-kinshasa": "CDF",
    "democratic republic of the congo": "CDF",
    "djibouti": "DJF",
    "egypt": "EGP",
    "equatorial guinea": "XAF",
    "eritrea": "ERN",
    "eswatini": "SZL",
    "swaziland": "SZL",
    "ethiopia": "ETB",
    "gabon": "XAF",
    "gambia": "GMD",
    "ghana": "GHS",
    "guinea": "GNF",
    "guinea-bissau": "XOF",
    "ivory coast": "XOF",
    "cote d'ivoire": "XOF",
    "kenya": "KES",
    "lesotho": "LSL",
    "liberia": "LRD",
    "libya": "LYD",
    "madagascar": "MGA",
    "malawi": "MWK",
    "mali": "XOF",
    "mauritania": "MRU",
    "mauritius": "MUR",
    "morocco": "MAD",
    "mozambique": "MZN",
    "namibia": "NAD",
    "niger": "XOF",
    "nigeria": "NGN",
    "rwanda": "RWF",
    "sao tome and principe": "STN",
    "saint helena": "SHP",
    "senegal": "XOF",
    "seychelles": "SCR",
    "sierra leone": "SLL",
    "somalia": "SOS",
    "south sudan": "SSP",
    "sudan": "SDG",
    "tanzania": "TZS",
    "togo": "XOF",
    "tunisia": "TND",
    "uganda": "UGX",
    "zambia": "ZMW",
    "zimbabwe": "ZWL",
    "western sahara": "MAD",

    # Americas
    "antigua and barbuda": "XCD",
    "barbados": "BBD",
    "bahamas": "BSD",
    "belize": "BZD",
    "bolivia": "BOB",
    "brazil": "BRL",
    "argentina": "ARS",
    "chile": "CLP",
    "colombia": "COP",
    "costa rica": "CRC",
    "cuba": "CUP",
    "dominica": "XCD",
    "dominican republic": "DOP",
    "ecuador": "USD",
    "el salvador": "USD",
    "grenada": "XCD",
    "guatemala": "GTQ",
    "guyana": "GYD",
    "haiti": "HTG",
    "honduras": "HNL",
    "jamaica": "JMD",
    "mexico": "MXN",
    "nicaragua": "NIO",
    "panama": "PAB",
    "paraguay": "PYG",
    "peru": "PEN",
    "saint kitts and nevis": "XCD",
    "saint lucia": "XCD",
    "saint vincent and the grenadines": "XCD",
    "suriname": "SRD",
    "trinidad and tobago": "TTD",
    "uruguay": "UYU",
    "venezuela": "VES",
    "canada": "CAD",
    "united states": "USD",
    "us": "USD",
    "usa": "USD",

    # Asia
    "afghanistan": "AFN",
    "armenia": "AMD",
    "azerbaijan": "AZN",
    "bahrain": "BHD",
    "bangladesh": "BDT",
    "bhutan": "BTN",
    "brunei": "BND",
    "cambodia": "KHR",
    "china": "CNY",
    "cyprus": "EUR",
    "georgia": "GEL",
    "hong kong": "HKD",
    "india": "INR",
    "indonesia": "IDR",
    "iran": "IRR",
    "iraq": "IQD",
    "israel": "ILS",
    "japan": "JPY",
    "jordan": "JOD",
    "kazakhstan": "KZT",
    "kuwait": "KWD",
    "kyrgyzstan": "KGS",
    "laos": "LAK",
    "lebanon": "LBP",
    "malaysia": "MYR",
    "maldives": "MVR",
    "mongolia": "MNT",
    "myanmar": "MMK",
    "nepal": "NPR",
    "north korea": "KPW",
    "oman": "OMR",
    "pakistan": "PKR",
    "palestine": "ILS",  # Israeli shekel used, with some use of JOD/Egyptian pound
    "philippines": "PHP",
    "qatar": "QAR",
    "russia": "RUB",
    "saudi arabia": "SAR",
    "singapore": "SGD",
    "south korea": "KRW",
    "sri lanka": "LKR",
    "syria": "SYP",
    "taiwan": "TWD",
    "tajikistan": "TJS",
    "thailand": "THB",
    "timor-leste": "USD",
    "turkmenistan": "TMT",
    "turkey": "TRY",
    "united arab emirates": "AED",
    "uae": "AED",
    "uzbekistan": "UZS",
    "vietnam": "VND",
    "yemen": "YER",

    # Europe
    "albania": "ALL",
    "andorra": "EUR",
    "austria": "EUR",
    "belarus": "BYN",
    "belgium": "EUR",
    "bosnia and herzegovina": "BAM",
    "bulgaria": "BGN",
    "croatia": "EUR",
    "czech republic": "CZK",
    "czechia": "CZK",
    "denmark": "DKK",
    "estonia": "EUR",
    "finland": "EUR",
    "france": "EUR",
    "germany": "EUR",
    "greece": "EUR",
    "hungary": "HUF",
    "iceland": "ISK",
    "ireland": "EUR",
    "italy": "EUR",
    "kosovo": "EUR",
    "latvia": "EUR",
    "liechtenstein": "CHF",
    "lithuania": "EUR",
    "luxembourg": "EUR",
    "malta": "EUR",
    "moldova": "MDL",
    "monaco": "EUR",
    "montenegro": "EUR",
    "netherlands": "EUR",
    "north macedonia": "MKD",
    "norway": "NOK",
    "poland": "PLN",
    "portugal": "EUR",
    "romania": "RON",
    "russia": "RUB",
    "san marino": "EUR",
    "serbia": "RSD",
    "slovakia": "EUR",
    "slovenia": "EUR",
    "spain": "EUR",
    "sweden": "SEK",
    "switzerland": "CHF",
    "ukraine": "UAH",
    "united kingdom": "GBP",
    "uk": "GBP",
    "vatican city": "EUR",

    # Oceania
    "australia": "AUD",
    "fiji": "FJD",
    "kiribati": "AUD",
    "marshall islands": "USD",
    "micronesia": "USD",
    "nauru": "AUD",
    "new zealand": "NZD",
    "palau": "USD",
    "papua new guinea": "PGK",
    "samoa": "WST",
    "solomon islands": "SBD",
    "tonga": "TOP",
    "tuvalu": "AUD",
    "vanuatu": "VUV",

    # Caribbean and special cases
    "aruba": "AWG",
    "curacao": "ANG",
    "sint maarten": "ANG",
    "cayman islands": "KYD",
    "bermuda": "BMD",
    "greenland": "DKK",
    "faroe islands": "DKK",

    # Aliases and alternate spellings are also supported:
    "united states of america": "USD",
    "european union": "EUR",
}

# ISO country code to currency mapping (2-letter codes)
ISO_COUNTRY_TO_CURRENCY = {
    # Major/commonly used countries
    "AF": "AFN",
    "AL": "ALL",
    "DZ": "DZD",
    "AO": "AOA",
    "AR": "ARS",
    "AM": "AMD",
    "AU": "AUD",
    "AT": "EUR",
    "AZ": "AZN",
    "BS": "BSD",
    "BH": "BHD",
    "BD": "BDT",
    "BB": "BBD",
    "BY": "BYN",
    "BE": "EUR",
    "BZ": "BZD",
    "BJ": "XOF",
    "BO": "BOB",
    "BA": "BAM",
    "BW": "BWP",
    "BR": "BRL",
    "BN": "BND",
    "BG": "BGN",
    "BF": "XOF",
    "BI": "BIF",
    "KH": "KHR",
    "CM": "XAF",
    "CA": "CAD",
    "CV": "CVE",
    "CF": "XAF",
    "TD": "XAF",
    "CL": "CLP",
    "CN": "CNY",
    "CO": "COP",
    "KM": "KMF",
    "CD": "CDF",
    "CG": "XAF",
    "CR": "CRC",
    "HR": "HRK",
    "CU": "CUP",
    "CY": "EUR",
    "CZ": "CZK",
    "DK": "DKK",
    "DJ": "DJF",
    "DM": "XCD",
    "DO": "DOP",
    "EC": "USD",
    "EG": "EGP",
    "SV": "USD",
    "GQ": "XAF",
    "ER": "ERN",
    "EE": "EUR",
    "SZ": "SZL",
    "ET": "ETB",
    "FJ": "FJD",
    "FI": "EUR",
    "FR": "EUR",
    "GA": "XAF",
    "GM": "GMD",
    "GE": "GEL",
    "DE": "EUR",
    "GH": "GHS",
    "GR": "EUR",
    "GD": "XCD",
    "GT": "GTQ",
    "GN": "GNF",
    "GW": "XOF",
    "GY": "GYD",
    "HT": "HTG",
    "HN": "HNL",
    "HU": "HUF",
    "IS": "ISK",
    "IN": "INR",
    "ID": "IDR",
    "IR": "IRR",
    "IQ": "IQD",
    "IE": "EUR",
    "IL": "ILS",
    "IT": "EUR",
    "JM": "JMD",
    "JP": "JPY",
    "JO": "JOD",
    "KZ": "KZT",
    "KE": "KES",
    "KI": "AUD",
    "KR": "KRW",
    "KW": "KWD",
    "KG": "KGS",
    "LA": "LAK",
    "LV": "EUR",
    "LB": "LBP",
    "LS": "LSL",
    "LR": "LRD",
    "LY": "LYD",
    "LI": "CHF",
    "LT": "EUR",
    "LU": "EUR",
    "MG": "MGA",
    "MW": "MWK",
    "MY": "MYR",
    "MV": "MVR",
    "ML": "XOF",
    "MT": "EUR",
    "MH": "USD",
    "MR": "MRU",
    "MU": "MUR",
    "MX": "MXN",
    "FM": "USD",
    "MD": "MDL",
    "MC": "EUR",
    "MN": "MNT",
    "ME": "EUR",
    "MA": "MAD",
    "MZ": "MZN",
    "MM": "MMK",
    "NA": "NAD",
    "NR": "AUD",
    "NP": "NPR",
    "NL": "EUR",
    "NZ": "NZD",
    "NI": "NIO",
    "NE": "XOF",
    "NG": "NGN",
    "NO": "NOK",
    "OM": "OMR",
    "PK": "PKR",
    "PW": "USD",
    "PA": "PAB",
    "PG": "PGK",
    "PY": "PYG",
    "PE": "PEN",
    "PH": "PHP",
    "PL": "PLN",
    "PT": "EUR",
    "QA": "QAR",
    "RO": "RON",
    "RU": "RUB",
    "RW": "RWF",
    "KN": "XCD",
    "LC": "XCD",
    "VC": "XCD",
    "WS": "WST",
    "SM": "EUR",
    "ST": "STN",
    "SA": "SAR",
    "SN": "XOF",
    "RS": "RSD",
    "SC": "SCR",
    "SL": "SLL",
    "SG": "SGD",
    "SK": "EUR",
    "SI": "EUR",
    "SB": "SBD",
    "SO": "SOS",
    "ZA": "ZAR",
    "SS": "SSP",
    "ES": "EUR",
    "LK": "LKR",
    "SD": "SDG",
    "SR": "SRD",
    "SE": "SEK",
    "CH": "CHF",
    "SY": "SYP",
    "TW": "TWD",
    "TJ": "TJS",
    "TZ": "TZS",
    "TH": "THB",
    "TL": "USD",
    "TG": "XOF",
    "TO": "TOP",
    "TT": "TTD",
    "TN": "TND",
    "TR": "TRY",
    "TM": "TMT",
    "TV": "AUD",
    "UG": "UGX",
    "UA": "UAH",
    "AE": "AED",
    "GB": "GBP",
    "US": "USD",
    "UY": "UYU",
    "UZ": "UZS",
    "VU": "VUV",
    "VA": "EUR",
    "VE": "VES",
    "VN": "VND",
    "YE": "YER",
    "ZM": "ZMW",
    "ZW": "ZWL",
}
