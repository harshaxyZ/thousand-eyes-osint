"""Module namespace - flat re-export so the registry stays one readable list."""

from . import (
    academic,
    ambient,
    bio_arm as _bio_arm,
    social_dorks as _social_dorks,
    bluesky_name as _bluesky_name,
    circadian as _circadian,
    commit_arm,
    dark_arm,
    devplatforms,
    domain_arm,
    email_arm,
    handle_arm,
    image_arm,
    mastodon_search as _mastodon_search,
    naver as _naver,
    pgp2,
    phone_arm,
    recovery_arm as _recovery_arm,
    records,
    search_arm,
    social_arm,
    social_profiles as _social_profiles,
    tools_arm,
    wmn,
)

# email
emailrep = email_arm.emailrep
gravatar = email_arm.gravatar
pgp_keys = email_arm.pgp_keys
mail_posture = email_arm.mail_posture
hudson_rock = email_arm.hudson_rock
xposedornot = email_arm.xposedornot
xposedornot_analytics = email_arm.xposedornot_analytics
leakcheck = email_arm.leakcheck
pwned_password = email_arm.pwned_password

# handle
github_user = handle_arm.github_user
keybase = handle_arm.keybase
bluesky = handle_arm.bluesky
mastodon = handle_arm.mastodon
hackernews = handle_arm.hackernews
stackexchange = handle_arm.stackexchange
telegram = handle_arm.telegram
reddit_arctic = handle_arm.reddit_arctic
npm_user = handle_arm.npm_user

# social / hobby
chess_com = social_arm.chess_com
lichess = social_arm.lichess
codeberg = social_arm.codeberg
devto = social_arm.devto
gitlab = social_arm.gitlab
dockerhub = social_arm.dockerhub
steam = social_arm.steam
namemc = social_arm.namemc

# domain
crtsh = domain_arm.crtsh
rdap_domain = domain_arm.rdap_domain
urlscan = domain_arm.urlscan
internetdb = domain_arm.internetdb
hackertarget = domain_arm.hackertarget

# ambient / search
wayback = ambient.wayback
ahmia = ambient.ahmia
searx = ambient.searx
dorks = ambient.dorks
brave = search_arm.brave
brave_dorks = search_arm.brave_dorks
social_dorks = _social_dorks.social_dorks
naver = _naver.naver
yandex_reverse = image_arm.yandex_reverse

# records
wikidata = records.wikidata
wikipedia = records.wikipedia
companies_house = records.companies_house
sec_fulltext = records.sec_fulltext
opensanctions = records.opensanctions
gleif = records.gleif
orcid = records.orcid
gdelt = records.gdelt
courtlistener = records.courtlistener
openalex = academic.openalex
huggingface = devplatforms.huggingface
semantic_scholar = devplatforms.semantic_scholar

# keys / identity
ubuntu_keyserver = pgp2.ubuntu_keyserver
github_commits = commit_arm.github_commits
bluesky_name = _bluesky_name.bluesky_name
mastodon_search = _mastodon_search.mastodon_search

# tools / dark
user_scanner = tools_arm.user_scanner
ransomware = dark_arm.ransomware
circadian = _circadian.circadian
wmn_sweep = wmn.sweep
phone_meta = phone_arm.phone_meta
recovery_probe = _recovery_arm.recovery_probe
bio_dorks = _bio_arm.bio_dorks
mine_breach_fields = _bio_arm.mine_breach_fields
mine_pronouns = _bio_arm.mine_pronouns

# social profiles
instagram = _social_profiles.instagram
twitter_profile = _social_profiles.twitter
tiktok_profile = _social_profiles.tiktok
snapchat_profile = _social_profiles.snapchat
telegram_profile = _social_profiles.telegram_profile
youtube_profile = _social_profiles.youtube_channel
reddit_profile = _social_profiles.reddit_profile
medium_profile = _social_profiles.medium_profile
twitch_profile = _social_profiles.twitch_profile
pinterest_profile = _social_profiles.pinterest_profile
scrape_url = _social_profiles.scrape_url
