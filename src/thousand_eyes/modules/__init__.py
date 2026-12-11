"""Module namespace - flat re-export so the registry stays one readable list."""

from . import (
    academic,
    ambient,
    bio_arm as _bio_arm,
    bluesky_name as _bluesky_name,
    circadian as _circadian,
    commit_arm,
    dark_arm,
    devplatforms,
    domain_arm,
    email_arm,
    email_intel as _email_intel,
    handle_arm,
    image_arm,
    mastodon_search as _mastodon_search,
    naver as _naver,
    pgp2,
    phone_arm,
    platform_urls as _platform_urls,
    recovery_arm as _recovery_arm,
    records,
    search_arm,
    sherlock_sweep,
    social_arm,
    tools_arm,
    wmn,
)

# email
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
platform_enrich = _platform_urls.enrich_findings

# email_intel
duolingo = _email_intel.duolingo
gravatar_extended = _email_intel.gravatar_extended
spotify_user = _email_intel.spotify_user
github_email = _email_intel.github_email
protonmail_check = _email_intel.protonmail_check
pastebin_user = _email_intel.pastebin_user
roblox_user = _email_intel.roblox_user
archive_org = _email_intel.archive_org
telegram_username = _email_intel.telegram_username
cashapp_user = _email_intel.cashapp_user
tiktok_user = _email_intel.tiktok_user
pinterest_user = _email_intel.pinterest_user
handle_metadata = _email_intel.handle_metadata
linktree_user = _email_intel.linktree_user
beacons_user = _email_intel.beacons_user
instagram_user = _email_intel.instagram_user
youtube_user = _email_intel.youtube_user
snapchat_user = _email_intel.snapchat_user
discord_lookup = _email_intel.discord_lookup
twitter_user = _email_intel.twitter_user
reddit_user = _email_intel.reddit_user
tumblr_user = _email_intel.tumblr_user
github_search_email = _email_intel.github_search_email
hashnode_user = _email_intel.hashnode_user
medium_user = _email_intel.medium_user
leetcode_user = _email_intel.leetcode_user
codechef_user = _email_intel.codechef_user
stackoverflow_user = _email_intel.stackoverflow_user
quora_user = _email_intel.quora_user
vimeo_user = _email_intel.vimeo_user
replit_user = _email_intel.replit_user
hackerrank_user = _email_intel.hackerrank_user
codeforces_user = _email_intel.codeforces_user
kaggle_user = _email_intel.kaggle_user
goodreads_user = _email_intel.goodreads_user
strava_user = _email_intel.strava_user
producthunt_user = _email_intel.producthunt_user
deviantart_user = _email_intel.deviantart_user
huggingface_user = _email_intel.huggingface_user
wakatime_user = _email_intel.wakatime_user
twitch_user = _email_intel.twitch_user
soundcloud_user = _email_intel.soundcloud_user
spotify_username = _email_intel.spotify_username
lastfm_user = _email_intel.lastfm_user
flickr_user = _email_intel.flickr_user
behance_user = _email_intel.behance_user
dribbble_user = _email_intel.dribbble_user
artstation_user = _email_intel.artstation_user
bandcamp_user = _email_intel.bandcamp_user
substack_user = _email_intel.substack_user
ko_fi_user = _email_intel.ko_fi_user
patreon_user = _email_intel.patreon_user
gumroad_user = _email_intel.gumroad_user
codepen_user = _email_intel.codepen_user
codesandbox_user = _email_intel.codesandbox_user
xda_user = _email_intel.xda_user
instructables_user = _email_intel.instructables_user
letterboxd_user = _email_intel.letterboxd_user
wattpad_user = _email_intel.wattpad_user
mix_user = _email_intel.mix_user
angel_co_user = _email_intel.angel_co_user
crunchbase_person = _email_intel.crunchbase_person
foursquare_user = _email_intel.foursquare_user
gravatar_extended2 = _email_intel.gravatar_extended2
npm_email = _email_intel.npm_email
pypi_email = _email_intel.pypi_email
peerlist_user = _email_intel.peerlist_user
contra_user = _email_intel.contra_user
daily_dev_user = _email_intel.daily_dev_user
chess_com_api = _email_intel.chess_com_api
twitter_intent = _email_intel.twitter_intent
facebook_lookup = _email_intel.facebook_lookup
tiktok_api = _email_intel.tiktok_api
skype_live = _email_intel.skype_live
vk_user = _email_intel.vk_user
wikipedia_user = _email_intel.wikipedia_user
sharechat_user = _email_intel.sharechat_user
koo_user = _email_intel.koo_user
josh_user = _email_intel.josh_user
medium_api = _email_intel.medium_api
github_gist = _email_intel.github_gist
pastebin_search = _email_intel.pastebin_search
sourcehut_user = _email_intel.sourcehut_user
gitea_user = _email_intel.gitea_user
lichess_api = _email_intel.lichess_api
steam_vanity = _email_intel.steam_vanity
itch_io_user = _email_intel.itch_io_user
roblox_profile = _email_intel.roblox_profile
minecraft_mojang = _email_intel.minecraft_mojang
twitter_communities = _email_intel.twitter_communities
bluesky_profile = _email_intel.bluesky_profile
mastodon_profile = _email_intel.mastodon_profile
keybase_profile = _email_intel.keybase_profile
telegram_search_web = _email_intel.telegram_search_web
youtube_channel = _email_intel.youtube_channel
github_pages = _email_intel.github_pages
hunter_io = _email_intel.hunter_io
intelius_dob = _email_intel.intelius_dob
perplexity_people = _email_intel.perplexity_people
google_cache_dork = _email_intel.google_cache_dork
notion_user = _email_intel.notion_user
coursera_user = _email_intel.coursera_user
udemy_user = _email_intel.udemy_user
tryhackme_user = _email_intel.tryhackme_user
hackthebox_user = _email_intel.hackthebox_user
exercism_user = _email_intel.exercism_user
scaler_user = _email_intel.scaler_user
unstop_user = _email_intel.unstop_user
gitlab_user = _email_intel.gitlab_user
dockerhub_user = _email_intel.dockerhub_user
npm_profile = _email_intel.npm_profile
twitter_check_v2 = _email_intel.twitter_check_v2
gravatar_v4 = _email_intel.gravatar_v4
public_records_india = _email_intel.public_records_india
gitbook_user = _email_intel.gitbook_user
lottiefiles_user = _email_intel.lottiefiles_user
figma_user = _email_intel.figma_user
vercel_user = _email_intel.vercel_user
netlify_user = _email_intel.netlify_user
render_user = _email_intel.render_user
hashnode_v2 = _email_intel.hashnode_v2
replit_profile = _email_intel.replit_profile
codeforces_contest = _email_intel.codeforces_contest
atcoder_user = _email_intel.atcoder_user
opengraph_check = _email_intel.opengraph_check
carrd_user = _email_intel.carrd_user
about_me_user = _email_intel.about_me_user
bio_link_user = _email_intel.bio_link_user
allmylinks_user = _email_intel.allmylinks_user
bereal_user = _email_intel.bereal_user
angel_broking = _email_intel.angel_broking
stackoverflow_teams = _email_intel.stackoverflow_teams
gfg_user = _email_intel.gfg_user
interviewbit_user = _email_intel.interviewbit_user
codingninjas_user = _email_intel.codingninjas_user
iiitd_profile = _email_intel.iiitd_profile
tcs_ion = _email_intel.tcs_ion
practo_check = _email_intel.practo_check
github_orgs = _email_intel.github_orgs
github_repos_check = _email_intel.github_repos_check
discord_server_check = _email_intel.discord_server_check
twitter_intent_v3 = _email_intel.twitter_intent_v3
github_full_profile = _email_intel.github_full_profile
leetcode_graphql = _email_intel.leetcode_graphql
codechef_api = _email_intel.codechef_api
hackerrank_api = _email_intel.hackerrank_api
slideshare_user = _email_intel.slideshare_user
academia_edu = _email_intel.academia_edu
researchgate_user = _email_intel.researchgate_user
stackoverflow_careers = _email_intel.stackoverflow_careers
twitter_analytics = _email_intel.twitter_analytics
google_scholar = _email_intel.google_scholar
pinterest_api = _email_intel.pinterest_api
youtube_official = _email_intel.youtube_official
instagram_scrape = _email_intel.instagram_scrape
xhs_user = _email_intel.xhs_user
twitter_bearer_check = _email_intel.twitter_bearer_check
twitter_bio_dork = _email_intel.twitter_bio_dork
facebook_graph = _email_intel.facebook_graph
twitter_handle_check = _email_intel.twitter_handle_check
quora_profile = _email_intel.quora_profile
reddit_karma = _email_intel.reddit_karma
stackexchange_network = _email_intel.stackexchange_network
telegram_username = _email_intel.telegram_username
github_email_search = _email_intel.github_email_search
gravatar_check_all = _email_intel.gravatar_check_all
npm_registry_email = _email_intel.npm_registry_email
pypi_registry_email = _email_intel.pypi_registry_email
naukri_check = _email_intel.naukri_check
linkedin_public = _email_intel.linkedin_public
xing_profile = _email_intel.xing_profile
wellfound_startup = _email_intel.wellfound_startup
internshala_check = _email_intel.internshala_check
apple_music_check = _email_intel.apple_music_check
spotify_user_check = _email_intel.spotify_user_check
twitch_api_check = _email_intel.twitch_api_check
tumblr_user = _email_intel.tumblr_user
flickr_api = _email_intel.flickr_api
vimeo_user_check = _email_intel.vimeo_user_check
strava_athlete = _email_intel.strava_athlete
goodreads_user = _email_intel.goodreads_user
letterboxd_user = _email_intel.letterboxd_user
medium_publication = _email_intel.medium_publication
substack_writer = _email_intel.substack_writer
patreon_creator = _email_intel.patreon_creator
pastebin_user = _email_intel.pastebin_user
github_gist_check = _email_intel.github_gist_check
stackoverflow_reputation = _email_intel.stackoverflow_reputation
github_starred_repos = _email_intel.github_starred_repos
github_followers_check = _email_intel.github_followers_check
telegram_channel_search = _email_intel.telegram_channel_search
discord_bots_check = _email_intel.discord_bots_check
codepen_profile = _email_intel.codepen_profile
jsfiddle_user = _email_intel.jsfiddle_user
producthunt_user = _email_intel.producthunt_user
indie_hacker = _email_intel.indie_hacker
internet_archive = _email_intel.internet_archive
keybase_full = _email_intel.keybase_full
gravatar_avatar_check = _email_intel.gravatar_avatar_check
foursquare_tips = _email_intel.foursquare_tips
tripadvisor_member = _email_intel.tripadvisor_member
huggingface_api = _email_intel.huggingface_api
wakatime_check = _email_intel.wakatime_check
devto_full = _email_intel.devto_full
codesandbox_user = _email_intel.codesandbox_user
hashnode_api = _email_intel.hashnode_api
twitter_intent_check = _email_intel.twitter_intent_check
github_events = _email_intel.github_events
gitlab_api_full = _email_intel.gitlab_api_full
npm_maintainer = _email_intel.npm_maintainer
docker_hub_api = _email_intel.docker_hub_api
sourcehut_full = _email_intel.sourcehut_full
bandcamp_artist = _email_intel.bandcamp_artist
soundcloud_api = _email_intel.soundcloud_api
twitter_nitter_check = _email_intel.twitter_nitter_check
facebook_username = _email_intel.facebook_username
tiktok_user_check = _email_intel.tiktok_user_check
youtube_at_handle = _email_intel.youtube_at_handle
snap_check = _email_intel.snap_check
mastodon_webfinger = _email_intel.mastodon_webfinger
bluesky_api = _email_intel.bluesky_api
threads_check = _email_intel.threads_check
beehiiv_newsletter = _email_intel.beehiiv_newsletter
ghost_blog = _email_intel.ghost_blog
gitea_api = _email_intel.gitea_api
forgejo_check = _email_intel.forgejo_check
php_net_user = _email_intel.php_net_user
stackoverflow_teams_check = _email_intel.stackoverflow_teams_check
pagerduty_check = _email_intel.pagerduty_check
coderwall_check = _email_intel.coderwall_check
xda_forums_check = _email_intel.xda_forums_check
osu_profile = _email_intel.osu_profile
speedrun_com = _email_intel.speedrun_com
artstation_check = _email_intel.artstation_check
behance_check = _email_intel.behance_check
dribbble_check = _email_intel.dribbble_check
deviantart_check = _email_intel.deviantart_check
pixiv_check = _email_intel.pixiv_check
vsco_check = _email_intel.vsco_check
instructables_check = _email_intel.instructables_check
sketchfab_check = _email_intel.sketchfab_check
