#!/usr/bin/env python3
import hashlib, html, ipaddress, json, os, re, socket, sys, time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime

import requests
import phonenumbers
from phonenumbers import carrier, geocoder, timezone, number_type
from rich.console import Console
from rich.table import Table
from rich.text import Text
from rich.progress import Progress

console = Console()
CFG = {"timeout": 10, "threads": 25, "proxy": "", "hibp": os.environ.get("HIBP_KEY", "")}
REPORT = {}
SES = requests.Session()
SES.headers.update({"User-Agent": "Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 Chrome/120 Mobile Safari/537.36",
                    "Accept-Language": "en-US,en;q=0.9"})

ART = r"""
                 .:+*#%%#####*++++-.
               :#%%*+*+-.....
             .=%%+++:..
           .=%#+++=.
          -%%+++.
   .   =%%+++-            ....
  #%+#%++=.         .:#%%%*:
  :#@%#+=           :*+:-*%#:
   .*@@#.         .-%*::-%%#.
    .-%@@%-.     .:=%%--%%-
       .:--=*+-:.:-#%%%%%%*.
          .:-*#%%%%%%%%%%%-
              .+%%%*+*%%%%%%%+...
              .+%@@%%%%*#%%%%%%%%*-.
               .*%@%%%%%%%%%%%%%%%#-.
               .*%%%%%%%%%%+#%%%%%%%*-.
              .=%%%%%%%%%%@%*%%%%%####=-==
              :*%%%%%%%%%%%%%*#%%%%#+=-==+
             .+=*%#%%%%%%%%%%%*%%#+**+-:-
            .-=::*-%%%%%%%%%%###*-*%###+:
            ...:..%%%%%%%%%%%:#:*+-:.
                 *%%%%%%%%%%%%%%.
                :#%%%%%%%%%%%%%%+
               .*%%%%%%%%%%%%%%%#.
              .=%%%%%%%%%%%%%%%%#:
              .+%%%%%%%%%%%%%%%%*.
                :+*#%%%@%%%%%%%%#:.
                  ..:==+*#%#*=-:.:-+***:.
"""

WORD = r"""
 ____  _   _    _    _   _ _____ ___  __  __
|  _ \| | | |  / \  | \ | |_   _/ _ \|  \/  |
| |_) | |_| | / _ \ |  \| | | || | | | |\/| |
|  __/|  _  |/ ___ \| |\  | | || |_| | |  | |
|_|   |_| |_/_/   \_\_| \_| |_| \___/|_|  |_|
"""

SITES = {
    "GitHub": ("https://github.com/{}", None, None),
    "GitLab": ("https://gitlab.com/{}", None, None),
    "Bitbucket": ("https://bitbucket.org/{}/", None, None),
    "Codeberg": ("https://codeberg.org/{}", None, None),
    "SourceForge": ("https://sourceforge.net/u/{}/profile/", None, None),
    "PyPI": ("https://pypi.org/user/{}/", None, None),
    "npm": ("https://www.npmjs.com/~{}", None, None),
    "RubyGems": ("https://rubygems.org/profiles/{}", None, None),
    "Crates.io": ("https://crates.io/users/{}", None, None),
    "NuGet": ("https://www.nuget.org/profiles/{}", None, None),
    "DockerHub": ("https://hub.docker.com/u/{}", None, None),
    "Packagist": ("https://packagist.org/packages/{}", None, None),
    "Replit": ("https://replit.com/@{}", None, None),
    "CodePen": ("https://codepen.io/{}", None, None),
    "Glitch": ("https://glitch.com/@{}", None, None),
    "HackerRank": ("https://www.hackerrank.com/{}", None, None),
    "LeetCode": ("https://leetcode.com/{}/", None, None),
    "Codeforces": ("https://codeforces.com/profile/{}", None, None),
    "CodeChef": ("https://www.codechef.com/users/{}", None, None),
    "TopCoder": ("https://www.topcoder.com/members/{}", None, None),
    "Kaggle": ("https://www.kaggle.com/{}", None, None),
    "Dev.to": ("https://dev.to/{}", None, None),
    "Hashnode": ("https://hashnode.com/@{}", None, None),
    "freeCodeCamp": ("https://www.freecodecamp.org/{}", None, None),
    "StackOverflow": ("https://stackoverflow.com/users/{}", None, None),
    "ProductHunt": ("https://www.producthunt.com/@{}", None, None),
    "IndieHackers": ("https://www.indiehackers.com/{}", None, None),
    "HackerNews": ("https://news.ycombinator.com/user?id={}", None, None),
    "Lobsters": ("https://lobste.rs/~{}", None, None),
    "Keybase": ("https://keybase.io/{}", None, None),
    "HackerOne": ("https://hackerone.com/{}", None, None),
    "Bugcrowd": ("https://bugcrowd.com/{}", None, None),
    "Launchpad": ("https://launchpad.net/~{}", None, None),
    "Gitee": ("https://gitee.com/{}", None, None),
    "OSDN": ("https://osdn.net/users/{}", None, None),
    "F-Droid": ("https://f-droid.org/en/packages/{}", None, None),
    "Reddit": ("https://www.reddit.com/user/{}/about.json", None, None),
    "Telegram": ("https://t.me/{}", "present", "tgme_page_extra"),
    "VK": ("https://vk.com/{}", None, None),
    "OK.ru": ("https://ok.ru/{}", None, None),
    "Tumblr": ("https://{}.tumblr.com", None, None),
    "Mastodon": ("https://mastodon.social/@{}", None, None),
    "Pinterest": ("https://www.pinterest.com/{}/", None, None),
    "Flickr": ("https://www.flickr.com/people/{}", None, None),
    "Imgur": ("https://imgur.com/user/{}", None, None),
    "Disqus": ("https://disqus.com/by/{}/", None, None),
    "Quora": ("https://www.quora.com/profile/{}", None, None),
    "Medium": ("https://medium.com/@{}", None, None),
    "LiveJournal": ("https://{}.livejournal.com", None, None),
    "Gravatar": ("https://en.gravatar.com/{}", None, None),
    "About.me": ("https://about.me/{}", None, None),
    "Linktree": ("https://linktr.ee/{}", None, None),
    "Carrd": ("https://{}.carrd.co", None, None),
    "Weibo": ("https://weibo.com/n/{}", None, None),
    "Douban": ("https://www.douban.com/people/{}/", None, None),
    "Pastebin": ("https://pastebin.com/u/{}", None, None),
    "Ello": ("https://ello.co/{}", None, None),
    "Minds": ("https://www.minds.com/{}", None, None),
    "Taringa": ("https://www.taringa.net/{}", None, None),
    "Yandex.Zen": ("https://zen.yandex.ru/{}", None, None),
    "Rutube": ("https://rutube.ru/u/{}/", None, None),
    "Drive2": ("https://www.drive2.ru/users/{}/", None, None),
    "Pikabu": ("https://pikabu.ru/@{}", None, None),
    "Habr": ("https://habr.com/ru/users/{}/", None, None),
    "Steam": ("https://steamcommunity.com/id/{}", "absent", "The specified profile could not be found"),
    "Twitch": ("https://www.twitch.tv/{}", None, None),
    "Chess.com": ("https://www.chess.com/member/{}", None, None),
    "Lichess": ("https://lichess.org/@/{}", None, None),
    "Scratch": ("https://scratch.mit.edu/users/{}/", None, None),
    "Itch.io": ("https://{}.itch.io", None, None),
    "Speedrun": ("https://www.speedrun.com/user/{}", None, None),
    "NationStates": ("https://www.nationstates.net/nation={}", None, None),
    "Roblox": ("https://www.roblox.com/user.aspx?username={}", None, None),
    "Newgrounds": ("https://{}.newgrounds.com", None, None),
    "GameJolt": ("https://gamejolt.com/@{}", None, None),
    "GiantBomb": ("https://www.giantbomb.com/profile/{}/", None, None),
    "Backloggd": ("https://www.backloggd.com/u/{}/", None, None),
    "RAWG": ("https://rawg.io/@{}", None, None),
    "Modrinth": ("https://modrinth.com/user/{}", None, None),
    "CurseForge": ("https://www.curseforge.com/members/{}", None, None),
    "osu!": ("https://osu.ppy.sh/users/{}", None, None),
    "PlayStation": ("https://psnprofiles.com/{}", "absent", "could not be found"),
    "SoundCloud": ("https://soundcloud.com/{}", None, None),
    "Spotify": ("https://open.spotify.com/user/{}", None, None),
    "Last.fm": ("https://www.last.fm/user/{}", None, None),
    "Bandcamp": ("https://{}.bandcamp.com", None, None),
    "Mixcloud": ("https://www.mixcloud.com/{}/", None, None),
    "AudioMack": ("https://audiomack.com/{}", None, None),
    "Genius": ("https://genius.com/{}", None, None),
    "Discogs": ("https://www.discogs.com/user/{}", None, None),
    "Smule": ("https://www.smule.com/{}", None, None),
    "ReverbNation": ("https://www.reverbnation.com/{}", None, None),
    "Vimeo": ("https://vimeo.com/{}", None, None),
    "Dailymotion": ("https://www.dailymotion.com/{}", None, None),
    "BitChute": ("https://www.bitchute.com/channel/{}/", None, None),
    "Rumble": ("https://rumble.com/user/{}", None, None),
    "Odysee": ("https://odysee.com/@{}", None, None),
    "Niconico": ("https://www.nicovideo.jp/user/{}", None, None),
    "Behance": ("https://www.behance.net/{}", None, None),
    "Dribbble": ("https://dribbble.com/{}", None, None),
    "DeviantArt": ("https://www.deviantart.com/{}", None, None),
    "ArtStation": ("https://www.artstation.com/{}", None, None),
    "Polycount": ("https://polycount.com/profile/{}", None, None),
    "Pixiv": ("https://www.pixiv.net/en/users/{}", None, None),
    "500px": ("https://500px.com/p/{}", None, None),
    "Wattpad": ("https://www.wattpad.com/user/{}", None, None),
    "AO3": ("https://archiveofourown.org/users/{}", None, None),
    "Blogger": ("https://{}.blogspot.com", None, None),
    "WordPress": ("https://{}.wordpress.com", None, None),
    "Substack": ("https://{}.substack.com", None, None),
    "FanfictionNet": ("https://www.fanfiction.net/u/{}", None, None),
    "Write.as": ("https://write.as/{}", None, None),
    "Hatena": ("https://{}.hatenablog.com", None, None),
    "Patreon": ("https://www.patreon.com/{}", None, None),
    "Ko-fi": ("https://ko-fi.com/{}", None, None),
    "BuyMeACoffee": ("https://www.buymeacoffee.com/{}", None, None),
    "Gumroad": ("https://{}.gumroad.com", None, None),
    "Etsy": ("https://www.etsy.com/shop/{}", None, None),
    "Fiverr": ("https://www.fiverr.com/{}", None, None),
    "Freelancer": ("https://www.freelancer.com/u/{}", None, None),
    "99designs": ("https://99designs.com/profiles/{}", None, None),
    "Wellfound": ("https://wellfound.com/u/{}", None, None),
    "CashApp": ("https://cash.app/${}", None, None),
    "PayPal.me": ("https://paypal.me/{}", None, None),
    "OpenSea": ("https://opensea.io/{}", None, None),
    "Rarible": ("https://rarible.com/{}", None, None),
    "NiftyGateway": ("https://niftygateway.com/@{}", None, None),
    "Metafilter": ("https://www.metafilter.com/user/{}", None, None),
    "Slashdot": ("https://slashdot.org/~{}", None, None),
    "XDA": ("https://forum.xda-developers.com/m/{}/", None, None),
    "SteamGifts": ("https://www.steamgifts.com/user/{}", None, None),
    "Trakt": ("https://trakt.tv/users/{}", None, None),
    "Letterboxd": ("https://letterboxd.com/{}/", None, None),
    "MyAnimeList": ("https://myanimelist.net/profile/{}", None, None),
    "AniList": ("https://anilist.co/user/{}", None, None),
    "Goodreads": ("https://www.goodreads.com/{}", None, None),
    "LibraryThing": ("https://www.librarything.com/profile/{}", None, None),
    "TripAdvisor": ("https://www.tripadvisor.com/members/{}", None, None),
    "Untappd": ("https://untappd.com/user/{}", None, None),
    "Strava": ("https://www.strava.com/athletes/{}", None, None),
    "Houzz": ("https://www.houzz.com/user/{}", None, None),
    "AngelList": ("https://angel.co/{}", None, None),
    "Crunchyroll": ("https://www.crunchyroll.com/user/{}", None, None),
    "Ask.fm": ("https://ask.fm/{}", None, None),
    "Badoo": ("https://badoo.com/en/{}", None, None),
    "Tagged": ("https://www.tagged.com/{}", None, None),
    "MeetMe": ("https://www.meetme.com/{}", None, None),
    "Plurk": ("https://www.plurk.com/{}", None, None),
    "Fark": ("https://www.fark.com/users/{}", None, None),
    "Giphy": ("https://giphy.com/{}", None, None),
    "Unsplash": ("https://unsplash.com/@{}", None, None),
    "Pexels": ("https://www.pexels.com/@{}", None, None),
    "Canva": ("https://www.canva.com/{}", None, None),
    "Figma": ("https://www.figma.com/@{}", None, None),
    "Notion": ("https://www.notion.so/{}", None, None),
    "Obsidian Forum": ("https://forum.obsidian.md/u/{}", None, None),
    "CrunchBase": ("https://www.crunchbase.com/person/{}", None, None),
    "F6S": ("https://www.f6s.com/{}", None, None),
    "Meetup": ("https://www.meetup.com/members/{}/", None, None),
    "Eventbrite": ("https://www.eventbrite.com/o/{}", None, None),
    "Couchsurfing": ("https://www.couchsurfing.com/people/{}", None, None),
    "Nextdoor": ("https://nextdoor.com/profile/{}", None, None),
    "AlternativeTo": ("https://alternativeto.net/user/{}/", None, None),
    "SlideShare": ("https://www.slideshare.net/{}", None, None),
    "Issuu": ("https://issuu.com/{}", None, None),
    "Scribd": ("https://www.scribd.com/{}", None, None),
    "Academia.edu": ("https://independent.academia.edu/{}", None, None),
    "ResearchGate": ("https://www.researchgate.net/profile/{}", None, None),
    "ORCID": ("https://orcid.org/{}", None, None),
    "Google Scholar": ("https://scholar.google.com/citations?user={}", None, None),
    "arXiv": ("https://arxiv.org/a/{}", None, None),
    "Khan Academy": ("https://www.khanacademy.org/profile/{}", None, None),
    "Duolingo": ("https://www.duolingo.com/profile/{}", None, None),
    "Memrise": ("https://www.memrise.com/user/{}/", None, None),
    "Coursera": ("https://www.coursera.org/user/{}", None, None),
    "Udemy": ("https://www.udemy.com/user/{}/", None, None),
    "edX": ("https://www.edx.org/u/{}", None, None),
    "Skillshare": ("https://www.skillshare.com/en/profile/{}", None, None),
    "TED": ("https://www.ted.com/profiles/{}", None, None),
    "Gitea.com": ("https://gitea.com/{}", None, None),
    "Framagit": ("https://framagit.org/{}", None, None),
    "Diaspora": ("https://joindiaspora.com/u/{}", None, None),
    "Pixelfed": ("https://pixelfed.social/{}", None, None),
    "Are.na": ("https://www.are.na/{}", None, None),
    "Flipboard": ("https://flipboard.com/@{}", None, None),
    "Digg": ("https://digg.com/@{}", None, None),
    "TypePad": ("https://{}.typepad.com", None, None),
    "Ficbook": ("https://ficbook.net/authors/{}", None, None),
    "Author.Today": ("https://author.today/u/{}", None, None),
    "Proza.ru": ("https://proza.ru/avtor/{}", None, None),
    "Stihi.ru": ("https://stihi.ru/avtor/{}", None, None),
    "Dzen Studio": ("https://dzen.ru/{}", None, None),
    "RuTracker": ("https://rutracker.org/forum/profile.php?mode=viewprofile&u={}", None, None),
    "Kwork": ("https://kwork.ru/user/{}", None, None),
    "Avito": ("https://www.avito.ru/user/{}", None, None),
    "HeadHunter": ("https://hh.ru/resume/{}", None, None),
    "LinkedIn": ("https://www.linkedin.com/in/{}", None, None),
    "Xing": ("https://www.xing.com/profile/{}", None, None),
    "Indeed": ("https://profile.indeed.com/{}", None, None),
}

DISPOSABLE = {"mailinator.com", "10minutemail.com", "guerrillamail.com", "tempmail.com", "yopmail.com",
              "trashmail.com", "temp-mail.org", "sharklasers.com", "getnada.com", "dispostable.com"}
LINE_TYPES = {0: "FIXED_LINE", 1: "MOBILE", 2: "FIXED_LINE_OR_MOBILE", 3: "TOLL_FREE", 4: "PREMIUM_RATE",
              5: "SHARED_COST", 6: "VOIP", 7: "PERSONAL", 8: "PAGER", 9: "UAN", 10: "VOICEMAIL", 99: "UNKNOWN"}


def banner():
    os.system("clear")
    console.print(Text(ART, style="bold red"))
    console.print(Text(WORD, style="bold red"))
    console.print(Text(f"      OSINT TOOLKIT  |  v3.0  |  {len(SITES)} sites\n", style="dim red"))


def get(url, **kw):
    kw.setdefault("timeout", CFG["timeout"])
    return SES.get(url, **kw)


def table(title, data):
    t = Table(title=title, border_style="red")
    t.add_column("Field", style="red")
    t.add_column("Value", overflow="fold")
    for k, v in data.items():
        t.add_row(str(k), str(v))
    console.print(t)


def apply_proxy():
    SES.proxies = {"http": CFG["proxy"], "https": CFG["proxy"]} if CFG["proxy"] else {}


def ask(prompt):
    try:
        return input(prompt).strip()
    except EOFError:
        return ""


def check_site(name, user):
    url, mode, marker = SITES[name]
    url = url.format(user)
    for attempt in range(3):
        try:
            r = get(url, allow_redirects=True)
            if r.status_code in (403, 429, 503, 999):
                time.sleep(1 + attempt)
                continue
            found = r.status_code == 200
            if found and mode == "absent":
                found = marker.lower() not in r.text.lower()
            elif found and mode == "present":
                found = marker in r.text
            if found and mode is None and len(r.text) < 300:
                found = False
            return name, url, found
        except requests.RequestException:
            time.sleep(0.7)
    return name, url, None


def variants(u):
    v = {u, u.replace(".", "_"), u.replace("_", "."), u.replace("_", "").replace(".", "")}
    return sorted(x for x in v if x)


def scan_user(user):
    res = []
    with Progress(console=console) as pb:
        task = pb.add_task(f"[red]{user}", total=len(SITES))
        with ThreadPoolExecutor(max_workers=min(CFG["threads"], 25)) as ex:
            for f in as_completed([ex.submit(check_site, n, user) for n in SITES]):
                res.append(f.result())
                pb.advance(task)

    errs = [n for n, u, f in res if f is None]
    if errs:
        console.print(f"[dim]Retrying {len(errs)} failed/blocked sites...[/]")
        retry = []
        with ThreadPoolExecutor(max_workers=10) as ex:
            for f2 in as_completed([ex.submit(check_site, n, user) for n in errs]):
                retry.append(f2.result())
        res = [r for r in res if r[0] not in errs] + retry

    res.sort(key=lambda x: (not x[2], x[0]))
    t = Table(title=f"Username: {user}", border_style="red")
    t.add_column("Site"); t.add_column("Status"); t.add_column("URL", overflow="fold")
    for n, u, f in res:
        if f:
            t.add_row(n, "[green]FOUND", u)
    console.print(t)
    ok = sum(1 for r in res if r[2]); err = sum(1 for r in res if r[2] is None)
    console.print(f"[bold red]Found: {ok}/{len(res)}  |  still blocked/error: {err}")
    REPORT.setdefault("username", {})[user] = [{"site": n, "url": u, "found": f} for n, u, f in res]
    return res


def do_username(user=None):
    user = user or ask("Nickname > ")
    if not user:
        return
    if ask("Check variants? (y/N) > ").lower() == "y":
        for v in variants(user):
            scan_user(v)
    else:
        scan_user(user)


def do_email(email=None):
    email = email or ask("Email > ")
    if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email):
        console.print("[red]Invalid format"); return None
    local, domain = email.split("@")
    res = {"email": email, "username_guess": local, "disposable": domain.lower() in DISPOSABLE}
    h = hashlib.md5(email.lower().encode()).hexdigest()

    try:
        r = get(f"https://www.gravatar.com/{h}.json")
        if r.status_code == 200:
            e = r.json()["entry"][0]
            res["gravatar"] = True
            res["gravatar_name"] = e.get("displayName")
            res["gravatar_location"] = e.get("currentLocation")
            res["gravatar_accounts"] = ", ".join(a.get("url", "") for a in e.get("accounts", []))
            res["gravatar_url"] = e.get("profileUrl")
        else:
            res["gravatar"] = False
    except Exception:
        res["gravatar"] = "error"

    try:
        r = get("https://api.github.com/search/users", params={"q": f"{email} in:email"})
        if r.status_code == 200 and r.json().get("total_count"):
            res["github"] = ", ".join(i["html_url"] for i in r.json()["items"])
    except Exception:
        pass

    try:
        r = get(f"https://emailrep.io/{email}")
        if r.status_code == 200:
            j = r.json(); d = j.get("details", {})
            res["emailrep"] = j.get("reputation")
            res["suspicious"] = j.get("suspicious")
            res["breach_flag"] = d.get("data_breach")
            res["credentials_leaked"] = d.get("credentials_leaked")
            res["profiles"] = ", ".join(d.get("profiles", []))
            res["first_seen"] = d.get("first_seen")
            res["last_seen"] = d.get("last_seen")
    except Exception:
        pass

    if CFG["hibp"]:
        try:
            r = get(f"https://haveibeenpwned.com/api/v3/breachedaccount/{email}",
                    headers={"hibp-api-key": CFG["hibp"], "user-agent": "phantom-osint"},
                    params={"truncateResponse": "true"})
            if r.status_code == 200:
                res["hibp_breaches"] = ", ".join(b["Name"] for b in r.json())
            elif r.status_code == 404:
                res["hibp_breaches"] = "none"
        except Exception:
            pass

    try:
        import dns.resolver
        res["mx"] = ", ".join(str(x.exchange) for x in dns.resolver.resolve(domain, "MX"))
        txt = [str(x) for x in dns.resolver.resolve(domain, "TXT")]
        res["spf"] = any("v=spf1" in x for x in txt)
        try:
            res["dmarc"] = any("DMARC1" in str(x) for x in dns.resolver.resolve("_dmarc." + domain, "TXT"))
        except Exception:
            res["dmarc"] = False
    except Exception:
        res["mx"] = "none / error"

    table(f"Email: {email}", res)
    REPORT.setdefault("email", {})[email] = res
    return local


def do_phone():
    num = ask("Phone (+7999...) > ")
    try:
        p = phonenumbers.parse(num, None)
    except phonenumbers.NumberParseException as e:
        console.print(f"[red]{e}"); return
    d = re.sub(r"\D", "", num)
    res = {
        "valid": phonenumbers.is_valid_number(p),
        "possible": phonenumbers.is_possible_number(p),
        "line_type": LINE_TYPES.get(number_type(p), "UNKNOWN"),
        "international": phonenumbers.format_number(p, phonenumbers.PhoneNumberFormat.INTERNATIONAL),
        "national": phonenumbers.format_number(p, phonenumbers.PhoneNumberFormat.NATIONAL),
        "e164": phonenumbers.format_number(p, phonenumbers.PhoneNumberFormat.E164),
        "country_code": p.country_code,
        "region_ru": geocoder.description_for_number(p, "ru"),
        "region_en": geocoder.description_for_number(p, "en"),
        "carrier": carrier.name_for_number(p, "ru"),
        "timezones": ", ".join(timezone.time_zones_for_number(p)),
        "whatsapp": f"https://wa.me/{d}",
        "telegram": f"https://t.me/+{d}",
        "viber": f"viber://chat?number=%2B{d}",
    }
    table(f"Phone: {num}", res)
    REPORT.setdefault("phone", {})[num] = res


def do_ip():
    ip = ask("IP > ")
    try:
        obj = ipaddress.ip_address(ip)
    except ValueError:
        console.print("[red]Invalid IP"); return
    if obj.is_private or obj.is_loopback:
        console.print("[yellow]Private/local IP - nothing public to find"); return
    data = {}
    try:
        data.update(get(f"http://ip-api.com/json/{ip}", params={
            "fields": "country,regionName,city,zip,lat,lon,timezone,isp,org,as,proxy,hosting,mobile,query"}).json())
        if "lat" in data:
            data["map"] = f"https://www.openstreetmap.org/?mlat={data['lat']}&mlon={data['lon']}&zoom=11"
    except Exception:
        pass
    try:
        data["rdns"] = socket.gethostbyaddr(ip)[0]
    except Exception:
        data["rdns"] = None
    try:
        r = get(f"https://rdap.org/ip/{ip}")
        if r.status_code == 200:
            j = r.json()
            data["rdap_name"] = j.get("name")
            data["rdap_range"] = f"{j.get('startAddress')} - {j.get('endAddress')}"
            data["rdap_country"] = j.get("country")
    except Exception:
        pass
    try:
        r = get(f"https://internetdb.shodan.io/{ip}")
        if r.status_code == 200:
            for k in ("ports", "hostnames", "tags", "vulns"):
                if r.json().get(k):
                    data[f"shodan_{k}"] = ", ".join(map(str, r.json()[k]))
    except Exception:
        pass
    table(f"IP: {ip}", data)
    REPORT.setdefault("ip", {})[ip] = data


def do_domain():
    dom = ask("Domain (example.com) > ").lower()
    if not re.match(r"^[a-z0-9.-]+\.[a-z]{2,}$", dom):
        console.print("[red]Invalid domain"); return
    data = {}
    try:
        import dns.resolver
        for rt in ("A", "AAAA", "MX", "NS", "TXT"):
            try:
                data[rt] = ", ".join(str(x) for x in dns.resolver.resolve(dom, rt))
            except Exception:
                pass
    except ImportError:
        pass
    try:
        r = get(f"https://rdap.org/domain/{dom}")
        if r.status_code == 200:
            j = r.json()
            for ev in j.get("events", []):
                data[f"whois_{ev.get('eventAction')}"] = ev.get("eventDate")
            data["status"] = ", ".join(j.get("status", []))
            data["nameservers"] = ", ".join(n.get("ldhName", "") for n in j.get("nameservers", []))
    except Exception:
        pass
    try:
        r = get(f"https://crt.sh/?q=%25.{dom}&output=json", timeout=25)
        if r.status_code == 200:
            subs = set()
            for row in r.json():
                for n in row.get("name_value", "").split("\n"):
                    subs.add(n.strip().lstrip("*."))
            data["subdomains_count"] = len(subs)
            data["subdomains"] = ", ".join(sorted(subs)[:40])
    except Exception:
        data["subdomains"] = "crt.sh timeout"
    table(f"Domain: {dom}", data)
    REPORT.setdefault("domain", {})[dom] = data


def do_full():
    user = ask("Nickname (Enter to skip) > ")
    email = ask("Email (Enter to skip) > ")
    if email:
        local = do_email(email)
        if local and not user and ask(f"Scan nickname '{local}' from email? (y/N) > ").lower() == "y":
            user = local
    if user:
        scan_user(user)


def do_settings():
    while True:
        console.print(f"\n[red][1][/] threads: {CFG['threads']}   [red][2][/] timeout: {CFG['timeout']}"
                      f"   [red][3][/] proxy: {CFG['proxy'] or 'off'}   [red][4][/] HIBP key: {'set' if CFG['hibp'] else 'no'}"
                      f"   [red][0][/] back")
        c = ask("settings > ")
        if c == "1":
            v = ask("threads (5-25) > ")
            if v.isdigit(): CFG["threads"] = max(5, min(25, int(v)))
        elif c == "2":
            v = ask("timeout sec (3-30) > ")
            if v.isdigit(): CFG["timeout"] = max(3, min(30, int(v)))
        elif c == "3":
            CFG["proxy"] = ask("proxy (e.g. socks5h://127.0.0.1:9050, empty = off) > ")
            apply_proxy()
        elif c == "4":
            CFG["hibp"] = ask("HIBP API key > ")
        else:
            break


def do_report():
    if not REPORT:
        console.print("[yellow]Nothing to save yet"); return
    d = os.path.expanduser("~/phantom_reports")
    os.makedirs(d, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    jp, hp = f"{d}/report_{stamp}.json", f"{d}/report_{stamp}.html"
    with open(jp, "w", encoding="utf-8") as f:
        json.dump(REPORT, f, indent=2, ensure_ascii=False, default=str)
    body = html.escape(json.dumps(REPORT, indent=2, ensure_ascii=False, default=str))
    links = "".join(f'<li><a href="{html.escape(x["url"])}">{html.escape(x["site"])}</a></li>'
                    for lst in REPORT.get("username", {}).values() for x in lst if x["found"])
    with open(hp, "w", encoding="utf-8") as f:
        f.write(f"<html><body style='background:#111;color:#eee;font-family:monospace'>"
                f"<h2 style='color:#e33'>PHANTOM report {stamp}</h2><ul>{links}</ul><pre>{body}</pre></body></html>")
    console.print(f"[green]Saved:\n{jp}\n{hp}")


MENU = [("Username search", do_username), ("Email lookup", do_email), ("Phone lookup", do_phone),
        ("IP lookup", do_ip), ("Domain lookup", do_domain), ("Full scan (nick + email)", do_full),
        ("Settings", do_settings), ("Save report", do_report)]


def main():
    apply_proxy()
    while True:
        banner()
        for i, (name, _) in enumerate(MENU, 1):
            console.print(f"  [bold red][{i}][/] {name}")
        console.print("  [bold red][0][/] Exit\n")
        c = ask("phantom > ")
        if c == "0":
            break
        if c.isdigit() and 1 <= int(c) <= len(MENU):
            MENU[int(c) - 1][1]()
            if MENU[int(c) - 1][1] is not do_settings:
                ask("\nEnter - back to menu...")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit(0)
