"""Bangladesh district gazetteer: official name (as in the boundary file) -> spelling
variants and Bangla name. Used to geocode news, bulletins and field reports."""

BN = {
    "Bagerhat": "বাগেরহাট", "Bandarban": "বান্দরবান", "Barguna": "বরগুনা", "Barisal": "বরিশাল", "Bhola": "ভোলা",
    "Bogra": "বগুড়া", "Brahamanbaria": "ব্রাহ্মণবাড়িয়া", "Chandpur": "চাঁদপুর", "Chittagong": "চট্টগ্রাম",
    "Chuadanga": "চুয়াডাঙ্গা", "Comilla": "কুমিল্লা", "Cox's Bazar": "কক্সবাজার", "Dhaka": "ঢাকা", "Dinajpur": "দিনাজপুর",
    "Faridpur": "ফরিদপুর", "Feni": "ফেনী", "Gaibandha": "গাইবান্ধা", "Gazipur": "গাজীপুর", "Gopalganj": "গোপালগঞ্জ",
    "Habiganj": "হবিগঞ্জ", "Jamalpur": "জামালপুর", "Jessore": "যশোর", "Jhalokati": "ঝালকাঠি", "Jhenaidah": "ঝিনাইদহ",
    "Joypurhat": "জয়পুরহাট", "Khagrachhari": "খাগড়াছড়ি", "Khulna": "খুলনা", "Kishoreganj": "কিশোরগঞ্জ",
    "Kurigram": "কুড়িগ্রাম", "Kushtia": "কুষ্টিয়া", "Lakshmipur": "লক্ষ্মীপুর", "Lalmonirhat": "লালমনিরহাট",
    "Madaripur": "মাদারীপুর", "Magura": "মাগুরা", "Manikganj": "মানিকগঞ্জ", "Maulvibazar": "মৌলভীবাজার",
    "Meherpur": "মেহেরপুর", "Munshiganj": "মুন্সীগঞ্জ", "Mymensingh": "ময়মনসিংহ", "Naogaon": "নওগাঁ", "Narail": "নড়াইল",
    "Narayanganj": "নারায়ণগঞ্জ", "Narsingdi": "নরসিংদী", "Natore": "নাটোর", "Nawabganj": "চাঁপাইনবাবগঞ্জ",
    "Netrakona": "নেত্রকোনা", "Nilphamari": "নীলফামারী", "Noakhali": "নোয়াখালী", "Pabna": "পাবনা",
    "Panchagarh": "পঞ্চগড়", "Patuakhali": "পটুয়াখালী", "Pirojpur": "পিরোজপুর", "Rajbari": "রাজবাড়ী", "Rajshahi": "রাজশাহী",
    "Rangamati": "রাঙ্গামাটি", "Rangpur": "রংপুর", "Satkhira": "সাতক্ষীরা", "Shariatpur": "শরীয়তপুর", "Sherpur": "শেরপুর",
    "Sirajganj": "সিরাজগঞ্জ", "Sunamganj": "সুনামগঞ্জ", "Sylhet": "সিলেট", "Tangail": "টাঙ্গাইল", "Thakurgaon": "ঠাকুরগাঁও",
}

ALIASES = {
    "Chittagong": ["Chattogram", "Chottogram"], "Barisal": ["Barishal"], "Bogra": ["Bogura"], "Comilla": ["Cumilla"],
    "Jessore": ["Jashore"], "Nawabganj": ["Chapainawabganj", "Chapai Nawabganj"], "Maulvibazar": ["Moulvibazar"],
    "Brahamanbaria": ["Brahmanbaria"], "Netrakona": ["Netrokona"], "Jhalokati": ["Jhalakathi", "Jhalokathi"],
    "Cox's Bazar": ["Coxs Bazar", "Cox’s Bazar", "Cox Bazar", "St Martin", "St. Martin", "Teknaf", "Ukhia"],
    "Khagrachhari": ["Khagrachari"], "Lakshmipur": ["Laxmipur"], "Narsingdi": ["Narshingdi"],
    "Patuakhali": ["Kuakata"], "Satkhira": ["Shyamnagar"], "Bagerhat": ["Mongla", "Sundarbans"],
    "Panchagarh": ["Tetulia", "Tentulia"], "Bhola": ["Char Fasson", "Manpura"], "Barguna": ["Pathorghata"],
    "Noakhali": ["Hatiya"], "Sunamganj": ["Tahirpur"], "Kurigram": ["Chilmari"],
}

DIVISIONS = {
    "Dhaka": "ঢাকা", "Chattogram": "চট্টগ্রাম", "Rajshahi": "রাজশাহী", "Khulna": "খুলনা",
    "Barishal": "বরিশাল", "Sylhet": "সিলেট", "Rangpur": "রংপুর", "Mymensingh": "ময়মনসিংহ",
}


def variants() -> list[tuple[str, str]]:
    """(needle, district) pairs, longest needles first."""
    out: list[tuple[str, str]] = []
    for d, bn in BN.items():
        out.append((d, d))
        out.append((bn, d))
        for a in ALIASES.get(d, []):
            out.append((a, d))
    return sorted(out, key=lambda x: -len(x[0]))
