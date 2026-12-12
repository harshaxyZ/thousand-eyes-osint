"""The new run: one email in, the graph drives the search and the graph prints.

This is the migration shape, and it is deliberately narrow. Everything that decides *what
to ask next* moves to the new engine - the investigation graph, the scheduler, the budget,
the measured yield - and so does the record of what was found: every field claim lives on
the investigation (`Investigation.claims`), and the dossier is built from it. The arms, the
verification and the field model are unchanged, so the output can still be compared line
for line against the old pipeline, which is the only honest way to know a refactor did not
quietly change the product.

What is different underneath:

  * There is no wave. Jobs are (node, arm) pairs in one queue ordered by measured yield, and
    a job that confirms a node adds new jobs while the run is in flight. That is the
    wildfire, and it is the same code path for the first hop and the fifth.
  * Every arm result is recorded as evidence on a node, with its url and the flag that says
    whether the source is keyed to the email. The graph knows what is proved; the scheduler
    reads that to decide what is worth asking next.
  * The budget is one object with named reserves, so the page reading cannot be starved by
    a sweep again.
"""

from __future__ import annotations

import asyncio
import re
import time

from ..dossier_model import Dossier
from ..http import Client
from ..identity.graph import Lead, LeadGraph
from ..workers import WorkerContext, ingest, run_specs, specs_for
from ..workers.mapping import handle_of, platform_of
from ..workers.pagefields import attach as attach_page_fields
from ..workers.profiles import enrich as enrich_profiles
from ..workers.verify import keyed_avatars, verify_findings
from .budget import Budget
from .domains import LEAD_DISCOUNT, domain_of, may_expand, prior
from .evidence import Evidence
from .graph import Investigation, KINDS
from .scheduler import Job, Scheduler

EMAIL_ARMS = ["user_scanner", "github_commits", "gravatar", "pgp", "keyserver",
              "mail_posture", "emailrep", "holehe", "hudsonrock", "xposedornot",
              "xposedornot_analytics", "leakcheck", "recovery_probe", "paste_search",
              "socialscan", "deep_dorks", "data_broker", "github_search", "pypi_npm",
              "news_dorks", "whois_pivot", "gmail_osint", "paste_intel",
              "username_permutation", "breach_timeline", "gravatar_osint",
              "appstore_lookup", "crt_email", "webmention_search",
              "email_header_analysis", "internet_archive_deep",
              "email_intel_advanced", "domain_emails", "image_dorks",
              "people_search", "email_validation_deep", "email_breach_intel",
              "email_account_intel", "image_intel", "email_header_deep",
              "breach_intel_deep", "llm_enrichment", "email_domain_intel",
              "osint_dorker", "email_permutation_intel", "paste_deep",
              "email_intel_deep", "email_provider_intel",
              "deepweb_intel", "corporate_intel2",
              "github_code_search", "email_dns_intel",
              "email_account_intel", "email_forensics",
              "email_deep_pivot_intel", "exposure_aggregator_intel",
              "phone_discovery_intel", "people_search_intel", "email_phone_pivot",
              "breach_exposure_intel", "paste_leak_intel", "dark_patterns_intel",
              "social_media_account_check", "real_identity_pivot", "google_dork_intel",
              "darkweb_surface_intel", "mass_account_checker", "phone_from_email_intel",
              "gravatar_full_intel", "email_account_discovery", "hibp_breach_intel", "xon_breach_detail", "india_identity_intel", "google_account_intel", "data_broker_intel", "real_phone_finder",
              "legal_public_intel",
              "education_email_intel", "volunteering_intel", "local_community_intel",
              "political_donation_intel", "job_posting_intel",
              "email_header_intel", "domain_registration_intel",
              "india_identity_intel_new", "real_phone_finder", "google_account_intel",
              "data_broker_intel", "pastebin_intel", "social_proof_intel",
              "academic_research_intel", "job_history_intel",
              "glassdoor_deep_intel", "naukri_deep_intel",
              "darkweb_mention_intel", "credential_exposure_intel", "paste_full_intel",
              "url_proof_enricher", "email_to_profile_linker",
              "bing_dork_engine", "duckduckgo_dork", "google_dork",
              "social_dork_deep", "dorks_aggregator",
              "llm_profile_extractor", "llm_breach_extractor",
              # --- breach_monitor_intel.py: email-focused breach arms ---
              "dehashed_intel", "leakcheck_intel", "spycloud_intel",
              "hashes_org_intel", "breachcompilation_intel", "intelx_intel",
              "leak_lookup_intel", "weleakinfo_intel", "snusbase_intel",
              "hashibi_intel", "breach_directory_intel", "ghostproject_intel",
              "h8mail_intel", "databreach_intel", "leakix_intel",
              # --- threat_intel.py: email-applicable threat arms ---
              "alienvault_otx_intel", "phishtank_intel", "google_safe_browsing_intel",
              "virustotal_hash_intel", "threatcrowd_intel", "censys_intel",
              "mxtoolbox_intel"]
HANDLE_ARMS = ["github", "keybase", "bluesky", "mastodon", "hackernews", "stackexchange",
               "telegram", "reddit", "npm", "gitlab", "dockerhub", "lichess", "devto",
               "steam", "codeberg", "namemc", "chess_com", "social_dorks",
               "instagram", "twitter_profile", "tiktok_profile", "snapchat_profile",
               "telegram_profile", "youtube_profile", "reddit_profile",
               "medium_profile", "twitch_profile", "pinterest_profile",
               "social_analyzer", "maigret",
               "linkedin_deep", "reddit_deep", "spotify_deep",
               "github_orgs", "github_repos_stats",
               "wayback_profile", "github_social_graph", "reddit_activity",
               "paste_search", "nexfil", "osrf", "deep_dorks", "data_broker",
               "github_search", "telegram_deep", "pypi_npm", "specialist",
               "bio_fingerprint", "news_dorks", "github_extended", "stackoverflow_deep",
               "medium_deep", "fediverse_search", "paste_intel", "activity_clock",
               "hackernews_deep", "bluesky_deep", "github_commits", "pkg_author",
               "cms_author", "leetcode_profile", "gaming_deep",
               "telegram_channel", "wayback_email",
               "youtube_deep", "instagram_osint", "tiktok_deep",
               "linkedin_public", "spotify_artist", "pinterest_deep", "twitch_deep",
               "github_sponsors", "keybase_proofs", "gitlab_extended",
               "bitbucket_profile", "devto_profile", "stackoverflow_deep",
               "medium_profile", "product_hunt", "npm_extended", "instagram_graph",
               "tumblr_profile", "quora_profile", "github_advanced",
               "snapchat_profile", "reddit_advanced",
               "discord_lookup", "telegram_advanced",
               "vimeo_profile", "flickr_profile", "strava_lookup",
               "chess_profiles", "design_platforms", "music_platforms",
               "sports_identity", "tryhackme_htb",
               "wellfound_profile", "github_org_intel",
               "mastodon_deep", "huggingface_deep", "github_pages_intel",
               "peerlist_profile", "pinterest_deep", "roblox_gaming",
               "telegram_username_search", "image_dorks", "cashapp_venmo",
               "github_contributions", "social_follower_intel",
               "substack_ghost", "replit_codepen", "artstation_deviantart",
               "linktree_bio", "calendly_intel", "kick_odysee", "freecodecamp_credly",
               "ens_web3", "indiehackers_lobsters", "etsy_gumroad",
               "vk_regional", "opensea_nft", "github_gist_intel",
               "document_dorks", "gaming_identity", "music_publishing",
               "dating_platforms", "professional_networks",
               "cloud_storage_intel", "cv_resume_intel", "handle_cross_check",
               "instagram_deep", "twitter_deep", "github_advanced2",
               "telegram_advanced2", "linkedin_intel", "tiktok_intel",
               "youtube_deep", "reddit_deep", "strava_fitness", "devto_hashnode",
               "image_search", "npm_pypi_intel", "pinterest_intel",
               "internet_archive_deep", "discord_intel", "image_dorks",
               "payment_intel", "osint_frameworks", "mastodon_handle_deep", "bluesky_deep",
               "telegram_groups_intel", "github_actions_intel", "leetcode_codeforces",
               "github_commits_deep", "rss_feed_intel", "instagram_threads",
               "handle_history", "cv_intel",
               "telegram_bot_intel", "github_org_deep",
               "apple_developer_intel", "github_stars_intel", "newsletter_intel",
               "social_media_archive", "product_intel", "forum_intel",
               "github_ecosystem", "gaming_deep2", "music_deep",
               "handle_permute", "financial_intel", "journalist_intel",
               "osint_aggregator", "dossier_builder", "dating_deep",
               "telegram_deep2", "llm_enrichment", "instagram_deep2",
               "tiktok_deep2", "osint_dorker",
               "github_social_intel", "twitter_social_intel",
               "reddit_social_intel", "linkedin_deep",
               "github_email_extractor", "paste_deep", "wayback_intel",
               "github_advanced3", "fediverse_deep", "namecheck_deep",
               "blog_intel", "npm_deep", "social_graph_intel",
               "osint_frameworks_deep", "dossier_deep",
               "image_reverse_intel", "handle_cross_intel",
               "telegram_intel_deep", "crunchbase_intel",
               "discord_intel", "github_contributions_intel",
               "youtube_deep", "pinterest_deep",
               "twitch_deep", "music_intel",
               "gaming_intel", "forum_intel",
               "portfolio_intel", "osint_aggregator",
               "location_intel", "advertising_intel",
               "groq_deep_enrichment", "github_deep2",
               "instagram_deep3", "twitter_deep2",
               "photo_intel", "wayback_deep",
               "tiktok_deep3", "reddit_deep2",
               "linkedin_deep2", "faceit_intel",
               "link_aggregator_intel", "newsletter_intel",
               "jobboard_intel", "rss_intel",
               "volunteer_intel", "crypto_intel",
               "academic_network_intel", "data_broker_deep",
               "art_platform_intel", "travel_intel",
               "music_platform_intel", "devops_intel",
               "influencer_intel", "fediverse_intel",
               "handle_variation_intel", "email_account_intel",
               "gaming_intel", "forum_intel",
               "social_sharing_intel", "dating_app_intel",
               "professional_intel", "location_intel",
               "namecheck_intel", "newsletter_deep_intel",
               "opensource_intel", "social_graph_deep",
               "alt_social_intel", "regional_social_intel",
               "hobby_intel", "telegram_deep_intel", "instagram_deep4",
               "geospatial_intel", "crypto_deep_intel", "snapchat_deep_intel",
               "medium_deep_intel", "youtube_deep_intel", "tiktok_deep4",
               "pinterest_deep_intel", "quora_intel", "photo_sharing_intel",
               "video_platform_intel", "music_streaming_intel", "sports_intel",
               "podcast_intel", "developer_identity_intel", "food_intel",
               "ecommerce_intel", "education_intel", "gov_records_intel",
               "financial_intel", "career_intel", "newsletter_creator_intel",
               "review_intel", "web3_intel", "ai_platform_intel", "gaming_deep_intel",
               "community_intel", "regional_social_intel", "dating_intel",
               "volunteer_nonprofit_intel", "portfolio_intel",
               "linktree_intel", "username_search_intel", "startup_intel",
               "public_exposure_intel", "paste_intel", "art_design_intel",
               "journalism_media_intel", "fitness_intel",
               "travel_intel", "qa_forum_intel", "livestream_intel",
               "legal_intel", "music_artist_intel", "photo_meta_intel",
               "political_intel", "software_registry_intel",
               "certification_intel", "finance_trading_intel", "federated_intel",
               "micro_blogging_intel", "devops_intel", "encyclopedia_intel",
               "media_aggregation_intel", "podcast_intel", "marketplace_intel",
               "academic_intel", "sports_intel", "food_recipe_intel",
               "gov_records_intel", "people_search_intel",
               "link_aggregator_deep_intel",
               "photo_platform_intel", "writing_blogging_intel",
               "gaming_platform_intel", "professional_network_intel",
               "handle_cross_platform_intel",
               "app_developer_intel", "social_activism_intel",
               "startup_ecosystem_intel", "health_wellness_intel",
               "document_intel", "regional_platform_intel",
               "creator_economy_intel", "newsletter_platform_intel",
               "dating_social_intel", "ecommerce_seller_intel",
               "travel_location_intel", "finance_crypto_intel",
               "volunteer_nonprofit_intel", "music_artist_intel",
               "fitness_sports_intel", "diy_maker_intel",
               "language_learning_intel", "architecture_design_intel",
               "parenting_family_intel", "activist_legal_intel",
               "gaming_esports_intel", "journalism_media_intel",
               "photography_visual_intel", "tech_forum_intel",
               "crowdfunding_intel", "realworld_identity_intel",
               "video_streaming_intel", "dating_app_intel",
               "science_research_intel", "political_civic_intel",
               "coding_challenge_intel", "homeservices_intel",
               "anime_manga_intel", "book_reading_intel",
               "sports_athlete_intel", "photography_stock_intel",
               "food_culinary_intel", "mental_health_intel",
               "startup_funding_intel", "legal_court_intel",
               "gaming_achievement_intel", "academia_scholar_intel",
               "podcast_audio_intel", "elearning_course_intel",
               "community_forum_intel", "domain_blogger_intel",
               "art_design_intel", "finance_investing_intel",
               "tech_news_intel", "open_data_intel",
               "wellness_fitness_intel", "music_production_intel",
               "localized_social_intel", "professional_cert_intel",
               "gaming_tabletop_intel", "genealogy_heritage_intel",
               "maker_tools_intel", "collab_project_intel",
               "final_sweep_intel",
               "india_social_intel", "entertainment_tracking_intel",
               "freelance_marketplace_intel", "competitive_coding_intel",
               "speaker_conference_intel", "video_alt_intel",
               "japanese_platform_intel", "open_corporate_intel",
               "instagram_deep_intel", "instagram_advanced_intel", "tiktok_advanced_intel", "linkedin_name_intel", "huggingface_intel", "replit_intel", "peerlist_intel", "opensea_web3_intel", "wattpad_bookshelf_intel", "matrix_fediverse_intel", "social_graph_account_intel",
               "chess_deep_intel", "letterboxd_intel", "gig_economy_intel",
               "coding_platform_intel",
               "goodreads_intel", "travel_nomad_intel", "music_deep_intel",
               "chess_gaming_intel", "spotify_deep_intel", "steam_gaming_intel",
               "strava_intel", "yelp_intel", "tripadvisor_intel",
               "knowledge_sharing_intel", "niche_social_intel",
               "ecommerce_seller_deep_intel", "portfolio_site_intel",
               "review_intel_deep",
               "speedrun_gaming_intel", "crypto_web3_intel", "podcast_host_intel",
               "open_source_intel", "volunteer_nonprofit_intel", "location_checkin_intel",
               "gaming_esports_deep_intel", "professional_learning_intel",
               "dev_community_intel", "art_design_intel", "sports_fitness_intel",
               "language_learning_intel", "crowdfunding_intel", "photography_intel",
               "news_blogging_intel", "book_reading_intel", "food_cooking_intel",
               "dating_social_intel",
               "music_production_intel", "video_streaming_intel", "academic_research_intel",
               "finance_investing_intel", "diy_maker_intel", "gaming_platform_intel",
               "wellness_health_intel", "elearning_cert_intel", "regional_social_intel",
               "professional_network_intel",
               "anime_manga_intel", "startup_entrepreneur_intel", "political_civic_intel",
               "sports_reference_intel", "lifestyle_fashion_intel", "github_extended_intel",
               "travel_booking_intel", "volunteer_service_intel", "genealogy_heritage_intel",
               "finance_intel", "art_creative_intel", "real_estate_intel",
               "volunteering_intel", "professional_networking_intel",
               "cryptocurrency_intel", "podcast_platforms_intel",
               "job_posting_intel",
               "discord_community_intel", "username_variation_intel",
               "newsletter_intel", "app_store_intel", "github_org_intel",
               "npm_package_intel", "twitter_advanced_intel",
               "snapchat_intel", "pinterest_deep_intel2",
               "india_identity_intel_new", "social_proof_intel",
               # New arms: replit, huggingface, opensea/web3, peerlist, matrix/fediverse, wattpad/fanfic, academic research, job history
               "replit_intel", "huggingface_intel", "opensea_web3_intel", "peerlist_intel",
               "matrix_fediverse_intel", "wattpad_bookshelf_intel",
               "academic_research_intel", "job_history_intel",
               "llm_profile_scraper",
               "llm_profile_extractor",
               "llm_bio_extractor",
               "username_intelligence",
               # --- New 8 professional identity arms ---
               "glassdoor_deep_intel", "crunchbase_person_intel", "angellist_intel",
               "naukri_deep_intel", "stackoverflow_deep_intel",
               "producthunt_intel", "hashnode_intel", "dev_to_intel",
               # --- New 10 social media deep intel arms ---
               "discord_deep_intel", "behance_intel", "substack_intel",
               "mastodon_intel", "flickr_intel", "vk_intel",
               "telegram_channel_intel",
               "mega_account_check",
               # Domain registration and news mention arms
               "domain_intel", "news_mention_intel",
               # Gaming platforms deep
               "faceit_intel", "speedrun_com_intel",
               "itch_io_intel", "backloggd_intel",
               "psnprofiles_intel", "retroachievements_intel",
               "myanimelist_intel", "letterboxd_intel",
               "trakt_tv_intel", "goodreads_intel",
               "producthunt_intel", "indiehackers_intel",
               "wellfound_intel",
               # Creative platforms
               "vsco_intel", "deviantart_intel",
               "artstation_intel", "behance_intel",
               "dribbble_intel", "redbubble_intel",
               "patreon_intel", "ko_fi_intel",
               "gumroad_intel", "soundcloud_deep_intel",
               "bandlab_intel", "musescore_intel",
               "substack_intel", "ghost_blog_intel",
               "linktree_intel", "carrd_intel",
               # --- New gaming platform arms ---
               "riot_games", "battle_net", "epic_games",
               "ubisoft_connect", "gog_galaxy", "itch_io_deep",
               "faceit_deep", "chess_deep", "speedrun_com", "gamertag_lookup",
               # --- New fitness / health arms ---
               "strava_athlete", "garmin_connect", "mapmyrun",
               "alltrails", "polarsteps", "wikiloc", "couchsurfing",
               # --- New entertainment tracking arms ---
               "goodreads", "letterboxd", "trakt_tv",
               "simkl", "myanimelist", "tripadvisor_profile",
               # --- New developer registry arms ---
               "cargo_crates", "nuget_profile", "rubygems",
               "hex_pm", "packagist",
               # --- New social platform arms ---
               "producthunt", "indiehackers", "angel_co",
               "wellfound", "mastodon_social", "bluesky_deep_v2",
               "threads_deep", "bereal_profile", "vsco",
               "tumblr_deep", "deviantart_deep", "artstation_deep",
               # --- New creator economy arms ---
               "behance_deep", "dribbble_deep", "fiverr_deep",
               "upwork_deep", "etsy_shop", "redbubble",
               "patreon_deep", "ko_fi", "buymeacoffee",
               "gumroad", "substack_deep", "ghost_blog",
               # --- New music platform arms ---
               "soundcloud_deep", "audiomack", "jamendo",
               "musescore", "bandlab",
               # --- New crypto / NFT arms ---
               "etherscan_ens", "opensea", "rarible",
               # --- New regional / fediverse arms ---
               "vk_deep", "rumble_deep", "odysee_deep",
               "kick_deep", "minds_deep", "mewe_deep",
               "diaspora_deep", "pixelfed_deep", "peertube_deep",
               "lemmy_deep", "kbin_deep",
               # --- New dating platform arms ---
               "okcupid_deep", "zoosk_deep", "plenty_of_fish", "match_deep",
               # --- New food / lifestyle arms ---
               "yelp_deep", "untappd_deep", "vivino_deep",
               "ratebeer_deep", "strava_club",
               # --- New professional platform arms ---
               "xing_profile", "researchgate_deep", "academia_edu",
               "speakerdeck_deep", "sessionize_deep", "slideshare_deep",
               "about_me_deep", "gravatar_profile",
               # --- New 70-arm batch: developer registries, education, crypto, art,
               #     professional networks, gaming trackers, music audio, local, misc ---
               # Developer package registries
               "crates_io_deep", "nuget_gallery", "rubygems_deep", "hex_packages",
               "maven_central", "conda_forge", "pub_dev",
               # Education platforms
               "coursera_profile", "edx_profile", "udemy_profile", "khan_academy",
               "duolingo_profile", "codecademy_profile", "codewars_profile",
               "exercism_profile", "brilliant_org", "pluralsight_profile",
               # Crypto / blockchain social
               "opensea_profile", "rarible_user", "foundation_app", "zora_profile",
               "lens_protocol", "farcaster_profile", "coinmarketcap_user", "etherscan_ens_deep",
               # Art / creative platforms
               "artfol_profile", "cara_app", "newgrounds_user", "inkblot_art",
               "redbubble_deep", "society6_shop", "zazzle_shop", "spreadshirt",
               # Professional network deep
               "toptal_profile", "hired_profile", "contra_profile", "malt_profile",
               "coroflot_profile", "designhill_designer",
               # Gaming tracker platforms
               "ign_user", "gamespot_user", "destructoid_user", "backloggd",
               "howlongtobeat", "giantbomb_user", "raptr_profile", "exophase",
               "psn_profiles_deep", "truetrophies", "trueachievements", "retroachievements",
               # Music / audio deep
               "setlist_fm", "discogs_profile", "rateyourmusic", "musicbrainz_user",
               "allmusic_artist", "genius_user",
               # Local places / community
               "yelp_user", "foursquare_user", "zomato_user", "tripadvisor_member",
               "airbnb_user",
               # Misc link / bio page platforms
               "about_me_profile", "linktree_deep", "taplink", "carrd_site",
               "notion_public", "bio_link", "beacons_ai", "milkshake_app",
               # Developer registry arms (developer_registry_intel.py)
               "crates_io_deep", "hex_pm_intel",
               "nuget_intel", "rubygems_intel",
               "codewars_intel", "exercism_intel",
               "duolingo_intel", "coursera_intel",
               "kaggle_intel", "stackoverflow_teams_intel",
               # Fitness and sports arms (fitness_sports_platforms.py)
               "strava_deep", "alltrails_intel",
               "mapmyrun_intel", "komoot_intel",
               "cycling_analytics_intel", "runkeeper_intel",
               "chess_deep_lookup", "fide_chess_intel",
               # Travel platforms (travel_platforms_intel.py)
               "tripadvisor_intel", "couchsurfing_intel",
               "nomadlist_intel", "polarsteps_intel",
               "inatgo_intel", "travelblog_intel",
               # Regional social platforms (regional_social_platforms.py)
               "vk_intel", "ok_ru_intel",
               "weibo_intel", "xing_intel",
               "taringa_intel", "mix_intel",
               "flipboard_intel", "diaspora_intel",
               # Writing and publishing (writing_publishing_intel.py)
               "medium_deep_intel", "wattpad_intel",
               "fanfiction_net_intel", "ao3_intel",
               "scribblehub_intel", "royal_road_intel",
               "goodreads_deep_intel", "librarything_intel", "bookwyrm_intel",
               # Tech community arms (tech_community_intel.py)
               "lobsters_intel", "tildes_intel",
               "fosstodon_intel", "codenewbie_intel",
               "showwcase_intel", "daily_dev_intel",
               "hashnode_deep_intel", "codenewbie_podcast_intel",
               "sourceforge_intel",
               # Photography and visual (photography_visual_intel.py)
               "five_hundred_px_intel", "flickr_deep_intel",
               "unsplash_intel", "pixabay_intel",
               "pexels_intel", "viewbug_intel",
               "smugmug_intel", "imgur_deep_intel",
               # Food and lifestyle (food_lifestyle_intel.py)
               "allrecipes_intel", "food_com_intel",
               "tastebook_intel", "myfitnesspal_intel",
               "cronometer_intel", "vivino_intel", "untappd_intel",
               # Crypto and blockchain identity (crypto_identity_intel.py)
               "mirror_xyz_intel", "farcaster_deep_intel",
               "lens_protocol_intel", "etherscan_profile_intel",
               "coingecko_intel", "opensea_deep_intel", "gitcoin_intel",
               # Academic and research arms (academic_research_intel.py)
               "academia_edu_intel", "researchgate_intel",
               "mendeley_intel", "semantic_scholar_deep",
               "arxiv_author_intel", "pubmed_author_intel", "ieee_xplore_intel",
               # Music platforms deep (music_platforms_deep.py)
               "lastfm_deep", "spotify_profile_intel",
               "bandcamp_intel", "audiomack_intel",
               "reverbnation_intel", "mixcloud_intel",
               "jamendo_intel", "genius_deep_intel",
               # Volunteer and nonprofit (volunteer_nonprofit_intel.py)
               "github_sponsors_intel", "open_collective_intel",
               "change_org_intel", "crowdfunding_intel",
               "indiegogo_intel", "volunteermatch_intel",
               # Forum and community (forum_community_intel.py)
               "reddit_deep_intel", "quora_deep_intel",
               "stackexchange_intel", "stackexchange_meta_intel",
               "wikipedia_editor_intel", "discourse_meta_intel",
               "lemmy_intel", "hackernews_deep_intel",
               # Paste sites (paste_darkweb_intel.py)
               "psbdmp_intel", "pastebin_public_intel",
               "ghostbin_intel", "rentry_intel",
               "github_gist_intel", "hastebin_intel",
               # Dating social intel (dating_social_intel.py)
               "okcupid_social_intel", "pof_social_intel",
               "hinge_social_intel", "coffee_meets_bagel_intel",
               "zoosk_social_intel", "bumble_social_intel",
               "eharmony_social_intel", "match_social_intel",
               "badoo_social_intel", "her_social_intel",
               # Pets & animals intel (pets_animals_intel.py)
               "rover_intel", "petfinder_intel",
               "thecatsite_intel", "bringfido_intel",
               "dogforum_intel", "akc_intel",
               "petcoach_intel", "petmd_intel",
               # Parenting & family intel (parenting_family_intel.py)
               "babycenter_intel", "whattoexpect_intel",
               "thebump_intel", "netmums_intel",
               "mumsnet_intel", "cafemom_intel",
               "mothering_intel", "babble_intel",
               # Language learning intel (language_learning_intel.py)
               "duolingo_social_intel", "hellotalk_intel",
               "tandem_intel", "italki_intel",
               "clozemaster_intel", "busuu_intel",
               "lingq_intel", "memrise_intel",
               "duolingo_intel", "anki_shared_intel",
               "pons_intel", "hello_talk_intel", "preply_intel",
               # wellness_mindfulness_intel.py
               "headspace_intel", "calm_intel", "insight_timer_intel",
               "habitica_intel", "streaks_intel", "bereal_intel",
               "notion_intel", "obsidian_publish_intel", "roam_research_intel",
               "logseq_intel", "goodreads_intel", "librarything_intel",
               "bookshop_intel", "storygraph_intel",
               # Security and hacker community (security_hacker_intel.py)
               "hackerone_intel", "bugcrowd_intel",
               "intigriti_intel", "ctftime_intel",
               "vulnhub_intel", "exploit_db_intel",
               "securitytrails_intel", "shodan_intel",
               # Streaming and entertainment (streaming_entertainment_intel.py)
               "youtube_deep_intel", "twitch_deep_intel",
               "tiktok_deep_intel", "kick_intel",
               "rumble_intel", "odysee_intel",
               "dailymotion_intel", "vimeo_deep_intel",
               # --- New job board arms ---
               "indeed_profile", "ziprecruiter_profile", "careerbuilder_profile",
               "monster_profile", "dice_profile", "simplyhired_profile",
               "lemon_io_profile", "braintrust_profile", "gun_io_profile",
               "remoteok_profile", "weworkremotely_profile", "flexjobs_profile",
               "powertofly_profile", "authentic_jobs_profile", "jooble_profile",
               # --- New freelance platform arms ---
               "freelancer_com_profile", "designcrowd_profile", "themeforest_profile",
               "creativemarket_profile", "microverse_profile", "workingnotworking_profile",
               "codecanyon_profile", "graphicriver_profile", "envato_elements_profile",
               "solidgigs_profile", "truelancer_profile", "hirable_profile",
               # Milestone: messaging + social (milestone_arms.py)
               "pinterest_deep_intel", "snapchat_intel",
               "telegram_deep", "discord_profile_intel",
               "whatsapp_business_intel", "line_intel",
               # Government and public records (government_public_records.py)
               "opensanctions_intel", "ofac_sdn_intel",
               "uk_companies_house_intel", "indian_mca_intel",
               "eu_vat_intel", "fec_donor_intel",
               # App store and developer (app_store_intel.py)
               "google_play_intel", "apple_developer_intel",
               "f_droid_intel", "chrome_webstore_intel",
               "firefox_addons_intel", "npm_deep_intel", "pypi_intel",
               # Domain analysis (domain_analysis_intel.py)
               "crtsh_intel", "shodan_host_intel",
               "virustotal_domain_intel", "urlscan_intel",
               "bgpview_intel", "who_is_intel",
               # Social analytics and link-in-bio (social_analytics_intel.py)
               "linktree_intel", "beacons_intel", "later_media_intel",
               "campsite_intel", "bio_link_intel", "allmylinks_intel",
               "carrd_intel", "about_me_intel", "gravatar_intel", "keybase_intel",
               # Professional networks (professional_networks_intel.py)
               "speakerdeck_intel", "slideshare_intel", "sessionize_intel",
               "lanyrd_intel", "papercall_intel", "crunchbase_intel",
               "angel_list_intel", "producthunt_intel",
               "indiehackers_intel", "makerlog_intel",
               # URL shortener intel (url_shortener_intel.py)
               "bitly_intel", "rebrandly_intel", "shortio_intel",
               "cutt_ly_intel", "tinyurl_intel",
               # Data broker intel (data_broker_intel.py)
               "pipl_intel", "spokeo_intel", "whitepages_intel",
               "intelius_intel", "peekyou_intel", "radaris_intel",
               "beenverified_intel", "truepeoplesearch_intel",
               # Email deep intel (email_deep_intel.py)
               "hunter_io_intel", "emailrep_intel", "snov_io_intel",
               "mailboxvalidator_intel", "gravatar_email_deep", "fullcontact_intel",
               # Phone deep intel (phone_deep_intel.py)
               "numverify_intel", "phoneinfoga_intel", "twilio_carrier_intel",
               "phonevalidator_intel", "sync_me_intel", "truecaller_intel",
               # Image search intel (image_search_intel.py)
               "google_images_intel", "tineye_intel", "yandex_images_intel",
               "bing_images_intel", "google_lens_intel", "pimeyes_intel",
               # Network privacy intel (network_privacy_intel.py)
               "ipapi_intel", "proxycheck_intel", "tor_exit_intel",
               "cloudflare_radar_intel", "greynoise_intel", "ipwhois_intel",
               # Gaming identity intel (gaming_identity_intel.py)
               "steamspy_intel", "faceit_intel", "esea_intel",
               "op_gg_intel", "tracker_gg_intel", "aternos_intel", "namemc_intel",
               # Startup tech ecosystem (startup_tech_intel.py)
               "techcrunch_intel", "ycombinator_intel", "f6s_intel",
               "startupschool_intel", "founder_institute_intel",
               "github_sponsors_deep_intel", "devpost_intel",
               "angel_co_startup_intel",
               # Dark web mention monitor (dark_web_mentions_intel.py)
               "intelx_public_intel", "psbdmp_deep_intel",
               "leakix_deep_intel", "dehashed_public_intel",
               "raidforums_archive_intel",
               "have_i_been_pwned_intel", "xposedornot_intel",
               # --- Sports analytics, maker/DIY, tabletop gaming, automotive ---
               "sports_analytics_intel",
               "maker_diy_intel",
               "tabletop_gaming_intel",
               "car_automotive_intel",
               # --- journalism / news CMS arms (journalism_news_intel.py) ---
               "wordpress_author_intel", "blogger_profile_intel",
               "typepad_intel", "tumblr_news_intel",
               "squarespace_intel", "weebly_intel",
               "wix_intel", "wordpress_org_intel",
               "drupal_org_intel", "joomla_ext_intel",
               # --- podcast platform additions (podcast_platforms_intel.py) ---
               "listennotes_intel", "podbean_intel",
               "buzzsprout_intel", "transistor_fm_intel",
               "simplecast_intel", "podomatic_intel",
               # --- newsletter platform additions (newsletter_intel.py) ---
               "ghost_newsletter_intel", "revue_newsletter_intel",
               "beehiiv_at_intel", "convertkit_creator_intel",
               "mailchimp_archive_intel", "constantcontact_intel",
               # --- media / press arms (media_press_intel.py) ---
               "medium_pub_intel", "muck_rack_intel",
               "journalism_co_uk_intel", "columbia_jr_intel",
               "the_intercept_intel", "vice_author_intel",
               "buzzfeed_author_intel", "vox_author_intel",
               "verge_author_intel", "techcrunch_author_intel",
               # --- fintech / crypto-exchange arms (fintech_intel.py) ---
               "cashapp_intel", "venmo_intel", "paypal_intel", "revolut_intel",
               "wise_intel", "robinhood_intel", "coinbase_intel", "binance_intel",
               "kraken_intel", "crypto_com_intel", "debank_intel", "zapper_intel",
               "zerion_intel", "gitcoin_profile_intel", "uniswap_intel",
               # --- e-commerce / marketplace arms (ecommerce_intel.py) ---
               "ebay_intel", "amazon_seller_intel", "etsy_intel", "depop_intel",
               "poshmark_intel", "mercari_intel", "vinted_intel", "grailed_intel",
               "stockx_intel", "gumtree_intel", "olx_intel", "flipkart_seller_intel",
               "shopee_intel", "lazada_intel", "craigslist_intel",
               # --- payment / creator monetisation arms (payment_intel.py) ---
               "patreon_intel", "buymeacoffee_intel", "kofi_intel", "gofundme_intel",
               "streamlabs_intel", "throne_intel", "boosty_intel", "subscribestar_intel",
               "fanbox_intel", "benevity_intel",
               # --- Home / interior design arms (home_design_intel.py) ---
               "houzz_intel", "apartment_therapy_intel", "room_intel",
               "home_design_intel_base", "pinterest_home_intel", "roomsketcher_intel",
               "homeaway_intel", "airbnb_host_intel", "couchsurfing_deep_intel",
               "hipcamp_intel", "hipflat_intel", "fixya_intel",
               "instructables_home_intel", "bhg_circle_intel", "dwell_intel",
               # --- Health & wellness arms (health_wellness_intel.py) ---
               "health_wellness_intel",
               "strava_health_intel", "fitbit_intel", "garmin_connect_intel",
               "myfitnesspal_deep_intel", "cronometer_deep_intel",
               "noom_intel", "headspace_intel", "calm_intel",
               "peloton_intel", "zwift_intel", "fitocracy_intel",
               "dailymile_intel", "sparkpeople_intel",
               # --- Medical professional arms (medical_professional_intel.py) ---
               "medical_professional_intel",
               "doximity_intel", "healthgrades_intel", "vitals_intel",
               "ratemds_intel", "practo_intel", "zocdoc_intel",
               "webmd_doctor_intel", "pubmed_researcher_intel",
               "orcid_deep_intel", "researchgate_deep_intel",
               # --- Mental health arms (mental_health_intel.py) ---
               "mental_health_intel",
               "talkspace_intel", "betterhelp_intel", "psychology_today_intel",
               "sevencups_intel", "forums_mentalhealth_intel",
               "mind_org_intel", "reachout_intel", "nami_community_intel",
               # --- Fashion & beauty arms (fashion_beauty_intel.py) ---
               "instagram_fashion_intel", "pinterest_fashion_intel",
               "polyvore_intel", "lookbook_intel", "chicisimo_intel",
               "fashiolista_intel", "stylewe_intel", "depop_fashion_intel",
               "vinted_fashion_intel", "poshmark_fashion_intel",
               "sephora_intel", "beautylish_intel", "influenster_intel",
               "beautytalk_intel", "covetfashion_intel",
               # --- Home & interior design arms (home_design_intel.py) ---
               "houzz_intel", "apartment_therapy_intel", "room_intel",
               "home_design_intel_base", "pinterest_home_intel",
               "roomsketcher_intel", "homeaway_intel", "airbnb_host_intel",
               "couchsurfing_deep_intel", "hipcamp_intel", "hipflat_intel",
               "fixya_intel", "instructables_home_intel", "bhg_circle_intel",
               "dwell_intel",
               # --- Arts & crafts arms (arts_crafts_intel.py) ---
               "ravelry_intel", "craftsy_intel", "etsy_maker_intel",
               "spoonflower_intel", "zazzle_intel", "redbubble_maker_intel",
               "society6_intel", "deviantart_maker_intel", "artsy_intel",
               "artstation_maker_intel", "behance_deep_maker_intel",
               "dribbble_maker_intel", "creativefabrica_intel",
               "cricut_intel", "silhouette_intel",
               # --- twitter_x_deep_intel.py: 15 arms ---
               "twitter_username_check", "twitter_id_lookup", "x_profile_deep",
               "nitter_intel", "twstalker_intel", "tweetbeaver_intel",
               "twitonomy_intel", "socialblade_twitter", "botometer_intel",
               "tweepdiff_intel", "truthsocial_intel", "parler_intel",
               "mastodon_intel", "gab_intel", "mewe_intel",
               # --- instagram_tiktok_deep.py: 15 arms ---
               "instagram_web_intel", "instagram_stories_intel", "tiktok_web_intel",
               "tiktok_bio_intel", "snapchat_public_intel", "vsco_intel",
               "BeReal_intel", "instagram_reel_intel", "threads_intel",
               "likee_intel", "triller_intel", "byte_intel",
               "clubhouse_intel", "twitter_spaces_intel", "audiospace_intel",
               # --- reddit_community_intel.py: 15 arms ---
               "reddit_user_deep", "reddit_subreddit_intel", "reddit_post_history",
               "lemmy_instance_intel", "kbin_intel", "beehaw_intel",
               "voat_intel", "saidit_intel", "ruqqus_intel",
               "aether_intel", "tildes_deep_intel", "lobsters_deep_intel",
               "hackernews_user_intel", "barnacl_es_intel", "dev_to_deep",
               # --- breach_monitor_intel.py: 15 breach detection arms ---
               "dehashed_intel", "leakcheck_intel", "spycloud_intel",
               "hashes_org_intel", "breachcompilation_intel", "intelx_intel",
               "leak_lookup_intel", "weleakinfo_intel", "snusbase_intel",
               "hashibi_intel", "breach_directory_intel", "ghostproject_intel",
               "h8mail_intel", "databreach_intel", "leakix_intel",
               # --- threat_intel.py: 15 new threat intelligence arms ---
               "alienvault_otx_intel", "abuseipdb_intel", "phishtank_intel",
               "google_safe_browsing_intel", "virustotal_hash_intel", "threatcrowd_intel",
               "censys_intel", "ipinfo_intel", "maxmind_intel",
               "ipqualityscore_intel", "fraud_labs_intel", "apivoid_intel",
               "blocklist_de_intel", "spamhaus_intel", "mxtoolbox_intel",
               # travel_location_intel.py
               "tripadvisor_profile_intel", "airbnb_host_intel",
               "booking_intel", "vrbo_intel", "couchsurfing_intel",
               "nomadlist_intel", "tripit_intel", "polarsteps_intel",
               "komoot_intel", "alltrails_intel", "mapillary_intel",
               "openstreetmap_intel", "geocaching_intel",
               # devtools_cloud_intel.py
               "vercel_intel", "netlify_intel", "heroku_intel",
               "digitalocean_intel", "cloudflare_community_intel",
               "aws_community_intel", "postman_intel",
               "jsfiddle_intel", "codesandbox_intel",
               "stackblitz_intel", "gitpod_intel",
               "railway_intel", "supabase_intel", "planetscale_intel",
               # photography_visual_intel.py
               "flickr_intel", "pixabay_intel", "unsplash_deep_intel",
               "pexels_intel", "shutterstock_intel", "fivehundredpx_intel",
               "viewbug_intel", "smugmug_intel", "behance_deep_intel",
               "dribbble_deep_intel", "artstation_deep_intel",
               "deviantart_deep_intel", "canva_intel", "figma_intel",
               # --- archive_web_intel.py: 15 web archive & corporate registry arms ---
               "wayback_machine_intel", "wayback_snapshots_intel", "archive_today_intel",
               "cachedview_intel", "timetravel_mementos_intel", "googlecache_intel",
               "archive_org_account_intel", "opencorporates_intel", "northdata_intel",
               "corpwatch_intel", "bbb_intel", "yelp_biz_intel",
               "google_my_business_intel", "foursquare_venue_intel", "tripadvisor_biz_intel",
               # legal_compliance_intel.py: legal/regulatory/IP arms
               "sec_edgar_intel", "fcc_license_intel",
               "patents_google_intel", "justia_intel",
               "courtlistener_intel", "patents_epo_intel",
               "trademark_intel",
               # --- opsec_exposure_intel.py: 15 OPSEC / digital exposure arms ---
               "google_footprint_intel", "bing_footprint_intel", "duckduckgo_footprint_intel",
               "web_mentions_intel", "pastebin_search_intel", "scribd_intel",
               "slideshare_deep_intel", "google_docs_intel", "dropbox_intel",
               "box_intel", "onedrive_intel", "gist_search_intel",
               "codepen_intel", "jsfiddle_intel", "repl_it_intel",
               # --- google_workspace_intel.py: 15 Google ecosystem arms ---
               "google_plus_intel", "google_scholar_intel", "youtube_channel_intel",
               "google_maps_intel", "google_play_deep", "gmail_check_intel",
               "google_calendar_intel", "google_sites_intel", "blogger_intel",
               "google_groups_intel", "picasa_intel", "google_classroom_intel",
               "google_meet_intel", "google_drive_intel", "google_myactivity_intel",
               # --- music_streaming_intel.py: 15 new music platform arms ---
               "spotify_artist_intel", "apple_music_intel",
               "soundcloud_deep_intel", "bandcamp_deep_intel",
               "audiomack_deep_intel", "reverbnation_deep_intel",
               "genius_artist_intel", "setlistfm_deep_intel",
               "discogs_deep_intel", "rateyourmusic_intel",
               "last_fm_deep_intel", "musicbrainz_intel",
               "allmusic_intel", "jamendo_deep_intel", "mixcloud_deep_intel",
               # --- education_mooc_intel.py: 15 education/MOOC arms ---
               "coursera_deep_intel", "edx_intel", "udemy_intel",
               "khan_academy_intel", "codecademy_deep_intel",
               "pluralsight_intel", "linkedin_learning_intel",
               "skillshare_intel", "teachable_deep_intel", "udacity_intel",
               "brilliant_intel", "datacamp_intel",
               "leetcode_deep_intel", "hackerrank_deep_intel",
               "codeforces_deep_intel",
               # --- influencer_analytics_intel.py: 15 influencer analytics arms ---
               "socialblade_intel", "socialblade_twitter_intel",
               "socialblade_instagram_intel", "socialblade_tiktok_intel",
               "hypeauditor_intel", "not_just_analytics_intel",
               "influencermarketinghub_intel", "klear_intel",
               "traackr_intel", "modash_intel", "phlanx_intel",
               "followerwonk_intel", "tweetreach_intel", "mention_intel", "brand24_intel",
               # --- content_creator_intel.py: 15 content creator arms ---
               "creator_economy_intel", "gumroad_intel", "stan_store_intel",
               "fourthwall_intel", "whop_intel", "circle_so_intel",
               "kajabi_intel", "teachable_intel", "thinkific_intel", "podia_intel",
               "mighty_networks_intel", "discourse_intel",
               "substack_deep_intel", "ghost_deep_intel", "beehiiv_deep_intel",
               # --- sports_esports_intel.py: 15 sports and esports arms ---
               "mlb_intel", "nfl_intel", "nba_intel", "espn_intel",
               "sofascore_intel", "whoscored_intel", "transfermarkt_intel",
               "sportsreference_intel", "liquipedia_intel", "vlr_gg_intel",
               "hltv_intel", "aoeelo_intel", "chess_speed_intel",
               "esportsearnings_intel", "gamersrdy_intel",
               # --- indian_platforms_intel.py: 15 India-specific platform arms ---
               "moj_intel", "josh_intel", "sharechat_intel", "koo_intel",
               "naukri_intel", "shine_intel", "acres_99_intel", "magicbricks_intel",
               "flipkart_profile_intel", "meesho_intel", "snapdeal_intel",
               "zomato_profile_intel", "swiggy_intel", "paytm_intel", "phonepe_intel",
               # --- chinese_platforms_intel.py: 15 Chinese/Asian platform arms ---
               "weibo_deep_intel", "wechat_intel", "bilibili_intel", "douyin_intel",
               "zhihu_intel", "tiktok_global_intel", "xhs_intel", "kuaishou_intel",
               "line_deep_intel", "kakao_intel", "naver_blog_intel", "naver_cafe_intel",
               "cyworld_intel", "twitter_jp_intel", "mixi_intel",
               # --- russian_platforms_intel.py: 15 Russian/Eastern European platform arms ---
               "vk_deep_intel", "ok_ru_deep_intel", "telegram_public_intel",
               "yandex_map_intel", "habr_intel", "pikabu_intel", "livejournal_intel",
               "myspace_russia_intel", "mail_ru_intel", "zveronline_intel",
               "avito_intel", "cian_intel", "hh_ru_intel", "superjob_intel",
               "linkedin_russia_intel",
               # --- academic_research_intel.py: 12 new academic arms ---
               "google_scholar_deep_intel", "semantic_scholar_deep_intel",
               "ssrn_intel", "pubmed_intel", "arxiv_intel",
               "orcid_deep_intel", "figshare_intel", "zenodo_intel",
               "loop_frontiers_intel", "publons_intel",
               "impactstory_intel", "dimensions_intel",
               # --- podcast_audio_intel.py: 15 individual podcast arms ---
               "spotify_podcast_intel", "apple_podcasts_intel",
               "google_podcasts_intel", "anchor_fm_intel",
               "podchaser_intel", "podbean_intel", "simplecast_intel",
               "buzzsprout_intel", "transistorfm_intel", "castos_intel",
               "redcircle_intel", "player_fm_intel", "listen_notes_intel",
               "castbox_intel", "overcast_intel",
               # --- volunteering_charity_intel.py: 15 volunteering/charity arms ---
               "justgiving_intel", "crowdfunder_intel", "gofundme_intel",
               "kickstarter_deep_intel", "indiegogo_intel",
               "opencollective_intel", "donorbox_intel", "fundrize_intel",
               "charity_navigator_intel", "give_org_intel",
               "globalgiving_deep_intel", "benevity_intel",
               "volunteer_world_intel", "workaway_intel", "worldpackers_intel",
               # --- crypto_blockchain_intel.py: 15 arms ---
               "etherscan_intel", "bscscan_intel", "polygonscan_intel",
               "debank_intel", "zerion_intel", "opensea_intel",
               "nftgo_intel", "magic_eden_intel", "solana_explorer_intel",
               "bitcoin_explorer_intel", "coinbase_profile_intel",
               "binance_profile_intel", "crypto_com_intel",
               "kraken_intel", "coingecko_portfolio_intel",
               # --- stock_trading_intel.py: 15 arms ---
               "robinhood_intel", "etoro_intel", "tradingview_intel",
               "stocktwits_intel", "seeking_alpha_intel", "motley_fool_intel",
               "zacks_intel", "finviz_intel", "m1_finance_intel",
               "wealthsimple_intel", "betterment_intel", "fundrise_intel",
               "angel_investing_intel", "carta_intel", "sharesies_intel",
               # --- job_career_intel.py: 15 arms ---
               "linkedin_deep_intel", "glassdoor_intel_new", "indeed_intel",
               "monster_intel", "ziprecruiter_intel", "wellfound_intel",
               "hired_intel", "toptal_intel", "upwork_intel",
               "fiverr_deep_intel", "freelancer_intel", "guru_intel",
               "people_per_hour_intel", "workmarket_intel", "designs_99_intel",
               # --- writing_publishing_intel.py: 15 arms ---
               "medium_deep_intel", "substack_deep_intel", "ghost_intel",
               "wordpress_deep_intel", "typepad_intel", "blogger_deep_intel",
               "write_as_intel", "dev_to_deep_intel", "hashnode_intel",
               "beehiiv_intel", "mirror_xyz_intel", "paragraph_xyz_intel",
               "readable_intel", "vocal_media_intel", "buttondown_intel",
               # --- community_forum_intel.py: 15 arms ---
               "discourse_intel", "flarum_intel", "vanilla_forums_intel",
               "phpbb_intel", "xenforo_intel", "invision_intel",
               "lemmy_deep_intel", "beehaw_deep_intel", "kbin_deep_intel",
               "lobsters_deep_intel", "tildes_deep_intel", "saidit_deep_intel",
               "voat_deep_intel", "mefi_intel", "slashdot_intel",
               # --- sports_news_intel.py: 15 arms ---
               "twitch_deep_intel", "youtube_gaming_intel", "dlive_intel",
               "trovo_intel", "kick_intel", "rumble_intel",
               "odysee_intel", "bitchute_intel", "nicovideo_intel",
               "afreecatv_intel", "nimo_intel", "booyah_intel",
               "medal_intel", "outplayed_intel", "streamable_intel",
               # --- food_beverage_intel.py: 15 arms ---
               "yelp_profile_intel", "zomato_intel", "opentable_intel",
               "allrecipes_intel", "food52_intel", "seriouseats_intel",
               "epicurious_intel", "cookpad_intel", "tasting_table_intel",
               "untappd_intel", "beeradvocate_intel", "ratebeer_intel",
               "vivino_intel", "delish_intel", "kitchn_intel",
               # --- pet_animal_intel.py: 15 pet/animal/veterinary arms ---
               "petfinder_intel", "dogster_intel", "catster_intel", "purina_intel", "vetstreet_intel",
               "petmd_intel", "iheartcats_intel", "iheartdogs_intel", "barkpost_intel", "rover_intel",
               "wag_intel", "birdwatchingdaily_intel", "xeno_canto_intel", "ebird_intel", "inaturalist_deep_intel",
               # --- fitness_sport_tracking_intel.py: 15 arms ---
               "runkeeper_intel", "mapmyfitness_intel", "nike_run_club_intel",
               "adidas_running_intel", "garmin_connect_deep_intel", "polar_flow_intel",
               "wahoo_intel", "sports_tracker_intel", "endomondo_intel",
               "fitbit_deep_intel", "whoop_intel", "oura_ring_intel",
               "eight_sleep_intel", "noom_intel", "myfitnesspal_deep_intel",
               # --- github_deep_intel.py: 15 GitHub/GitLab/Bitbucket/Codeberg deep arms ---
               "github_contributions_graph", "github_orgs_intel",
               "github_starred_intel", "github_gists_intel",
               "gitlab_deep_intel", "bitbucket_intel",
               "sourcehut_intel", "codeberg_intel",
               "gitea_intel", "forgejo_intel",
               "launchpad_intel", "phabricator_intel",
               "gitkraken_intel", "azure_devops_intel", "jetbrains_space_intel",
               # --- stackoverflow_deep2_intel.py: 15 Stack Exchange network arms ---
               "stackoverflow_deep2_intel", "stackexchange_meta_intel",
               "superuser_intel", "serverfault_deep_intel",
               "askubuntu_intel", "security_stackexchange_intel",
               "mathoverflow_intel", "devops_stackexchange_intel",
               "apple_stackexchange_intel", "android_stackexchange_intel",
               "gaming_stackexchange_intel", "travel_stackexchange_intel",
               "cooking_stackexchange_intel", "movies_stackexchange_intel",
               "networkengineering_stackexchange_intel",
               # --- ansible_devops_intel.py: 15 DevOps/package registry arms ---
               "ansible_galaxy_intel", "terraform_registry_intel",
               "docker_hub_deep_intel", "pypi_deep_intel",
               "rubygems_deep_intel", "nuget_deep_intel",
               "cargo_deep_intel", "pub_dev_intel",
               "maven_deep_intel", "gradle_intel",
               "hackage_intel", "cran_intel",
               "conda_forge_intel", "homebrew_intel", "openwrt_intel",
               # --- streaming_video_intel.py: 15 video streaming arms ---
               "youtube_channel_deep_intel", "twitch_streamer_intel",
               "dailymotion_intel", "vimeo_deep_intel", "peertube_intel",
               "lbry_intel", "brightcove_intel", "wistia_intel",
               "uscreen_intel", "vzaar_intel", "jwplayer_intel",
               "kaltura_intel", "sproutvideo_intel", "vidyard_intel",
               "vzaar_deep_intel",
               # --- music_artist_intel.py: 15 music artist arms ---
               "spotify_artist_deep_intel", "apple_music_artist_intel",
               "youtube_music_intel", "soundcloud_deep_intel", "tidal_intel",
               "amazon_music_intel", "pandora_intel", "napster_intel",
               "deezer_intel", "audiomack_deep_intel", "beatport_intel",
               "traxsource_intel", "resident_advisor_intel",
               "mixcloud_deep_intel", "bandlab_intel",
               # --- wearables_iot_intel.py: 15 wearables/IoT arms ---
               "smartthings_intel", "home_assistant_intel",
               "hackaday_io_intel", "wyzecam_intel", "arlo_intel",
               "ring_intel", "nest_intel", "hubitat_intel",
               "openhab_intel", "apple_homekit_intel",
               "samsung_connect_intel", "philips_hue_intel",
               "vera_intel", "wink_intel", "particle_intel",
               # --- sports_celebrity_intel.py: 11 athlete/esports arms ---
               "espn_athlete_intel", "sofascore_intel", "transfermarkt_intel",
               "sports_reference_intel", "nba_intel", "fifa_intel",
               "chess_com_deep_intel", "lichess_deep_intel",
               "faceit_deep_intel", "op_gg_deep_intel", "trackmania_intel",
               # --- government_public_intel.py: 15 government/public records arms ---
               "govinfo_intel", "opensecrets_intel", "fec_intel", "congress_intel",
               "whitehouse_intel", "govtrack_intel", "ballot_pedia_intel",
               "open_data_intel", "uk_parliament_intel", "eu_parliament_intel",
               "world_bank_intel", "transparency_intel", "open_corporates_deep_intel",
               "sanction_list_intel", "integrity_watch_intel",
               # --- security_research_intel.py: 15 security/CTF arms ---
               "hackerone_intel", "bugcrowd_intel", "intigriti_intel",
               "ctftime_intel", "vulnhub_intel", "exploit_db_intel",
               "shodan_intel", "virustotal_intel", "snyk_intel",
               "securitytrails_intel", "pwnedlabs_intel", "tryhackme_intel",
               "hackthebox_intel", "root_me_intel", "pwn_college_intel",
               # --- genealogy_ancestry_intel.py: 15 genealogy/ancestry arms ---
               "ancestry_intel", "findagrave_intel", "familysearch_intel",
               "geni_intel", "wikitree_intel", "myheritage_intel",
               "werelate_intel", "fold3_intel", "newspapers_com_intel",
               "archives_gov_intel", "chronicling_america_intel",
               "gramps_intel", "irishgenealogy_intel", "geneanet_intel",
               "rootsweb_intel",
               # --- dating_niche_intel.py: 15 dating/social/niche platform arms ---
               "tinder_intel", "hinge_intel", "bumble_deep_intel",
               "okcupid_intel", "plenty_of_fish_intel", "grindr_intel",
               "scruff_intel", "her_app_intel", "badoo_intel",
               "meetic_intel", "match_intel", "zoosk_intel",
               "coffee_meets_bagel_intel", "eharmony_intel", "lovoo_intel",
               # --- gaming_hardware_intel.py: 14 arms ---
               "razer_intel", "logitech_intel", "corsair_intel", "asus_rog_intel",
               "nvidia_intel", "amd_intel", "steelseries_intel", "pcmasterrace_intel",
               "twitch_intel", "discord_lookup_intel",
               "xbox_live_intel", "psn_intel", "nintendo_intel", "gog_intel",
               # --- lifestyle_fashion_intel.py: 15 arms ---
               "pinterest_deep_intel", "tumblr_deep_intel", "lookbook_deep_intel",
               "polyvore_intel", "depop_deep_intel", "poshmark_deep_intel",
               "vinted_deep_intel", "sephora_intel", "ulta_intel", "beautylish_intel",
               "stylewe_intel", "fashionbeans_intel", "coveteur_intel",
               "hypebeast_intel", "stockx_intel",
               # --- latin_american_intel.py: 15 LATAM/Spanish/Portuguese/global platform arms ---
               "mercadolibre_intel", "rappi_intel", "cornershop_intel",
               "olx_intel", "enjoei_intel", "elo7_intel",
               "ciao_intel", "taringa_intel", "letras_intel",
               "ifunny_intel", "amino_intel", "wattpad_intel",
               "deviantart_intel", "twitter_latam_intel", "linkedin_latam_intel",
               # --- environment_sustainability_intel.py: 15 arms ---
               "inat_intel", "ebirdlist_intel", "alltrails_deep_intel",
               "strava_deep_intel", "peakbagger_intel", "summitpost_intel",
               "mountainproject_intel", "cragconnect_intel",
               "wildernessconnect_intel", "globalforestwatch_intel",
               "carbonfootprint_intel", "replanet_intel",
               "climatecolab_intel", "greenpeace_intel", "treesforall_intel",
               # --- academic_publisher_intel.py: 15 academic publisher/database arms ---
               "ssrn_intel", "zenodo_intel", "figshare_intel", "dryad_intel",
               "osf_io_intel", "academia_edu_intel", "mendeley_intel", "zotero_intel",
               "pubpeer_intel", "researchgate_deep_intel", "loop_frontiers_intel",
               "nih_reporter_intel", "springer_intel", "wiley_intel", "plos_intel",
               # --- digital_nomad_remote_intel.py: 15 arms ---
               "nomadlist_intel", "remote_ok_intel", "toptal_deep_intel",
               "malt_intel", "contra_intel", "99designs_intel",
               "codementor_intel", "reedsy_intel", "twine_intel", "bark_intel",
               "taskrabbit_intel", "gigsalad_intel", "alignable_intel",
               "proofhub_intel", "superpeer_intel",
               # --- devops_infrastructure_intel.py: 14 arms ---
               "docker_hub_intel", "hashicorp_intel", "kubernetes_intel",
               "grafana_intel", "jenkins_intel", "elastic_intel",
               "atlassian_intel", "jfrog_intel", "cloudflare_community_deep_intel",
               "mongo_intel", "redis_intel", "cypress_intel",
               "sentry_intel", "postman_community_intel",
               # --- automotive_intel.py: 14 arms ---
               "edmunds_intel", "cars_com_intel", "autotrader_intel",
               "motorsport_intel", "f1_fantasy_intel", "bimmerpost_intel",
               "ford_forum_intel", "miata_net_intel", "caranddriver_intel",
               "topgear_intel", "jalopnik_intel", "hemmings_intel",
               "bring_a_trailer_intel", "rennlist_intel",
               # --- local_business_intel.py: 15 local business directory / review platform arms ---
               "yelp_deep_intel", "google_maps_intel", "tripadvisor_deep_intel",
               "angi_intel", "homeadvisor_intel", "thumbtack_intel",
               "houzz_deep_intel", "hipages_intel", "bark_deep_intel",
               "checkatrade_intel", "rated_people_intel", "bidvine_intel",
               "yellow_pages_intel", "bbb_deep_intel", "manta_intel",
               # --- creator_economy_intel.py: 15 bio-link / creator economy arms ---
               "gumroad_deep_intel", "stan_store_intel",
               "linktree_deep_profile_intel", "beacons_deep_intel",
               "later_intel", "lnk_bio_intel", "bio_link_deep_intel",
               "tap_bio_intel", "milkshake_intel", "carrd_deep_intel",
               "about_me_deep_intel", "flavors_intel", "fold_io_intel",
               "typedream_intel", "universe_intel",
               # --- travel_adventure_intel.py: 15 travel/adventure/tourism platform arms ---
               "iata_intel", "couchsurfing_intel", "warmshowers_intel",
               "travelfish_intel", "lonely_planet_intel", "roughguides_intel",
               "matador_intel", "travel_blog_intel", "globalgrind_travel_intel",
               "thorn_tree_intel", "world_nomads_intel", "kayak_intel",
               "hostelworld_intel", "booking_com_intel", "wikivoyage_intel",
               # --- blockchain_web3_intel.py: 13 new Web3/NFT/DeFi arms ---
               "rarible_intel", "foundation_intel", "superrare_intel",
               "nifty_gateway_intel", "zora_intel", "lens_intel",
               "mirror_xyz_intel", "paragraph_xyz_intel", "gitcoin_intel",
               "dework_intel", "coordinape_intel", "guild_xyz_intel",
               "snapshot_intel",
               # --- education_deep_intel.py: 15 education/learning/certification platform arms ---
               "udemy_intel", "coursera_intel_deep", "edx_intel",
               "pluralsight_intel", "skillshare_intel", "khan_academy_intel",
               "codecademy_intel", "treehouse_intel", "freeCodeCamp_intel",
               "sololearn_intel", "brilliant_intel", "quizlet_intel",
               "open_university_intel", "futurelearn_intel", "credly_intel",
               # --- east_asian_intel.py: 15 Japanese/Korean/Chinese platform arms ---
               "niconico_intel", "pixiv_intel", "booth_pm_intel",
               "fantia_intel", "skeb_intel", "marshmallow_qa_intel",
               "naver_intel", "kakao_story_intel", "weibo_cn_intel",
               "zhihu_cn_intel", "bilibili_space_intel", "douyin_user_intel",
               "vtuber_wiki_intel", "twitter_ja_intel", "line_at_intel",
               # --- spiritual_wellness_intel.py: 10 new spiritual/wellness arms ---
               "insight_timer_deep_intel", "headspace_community_intel",
               "calm_intel_deep", "mindbodyonline_intel", "yoga_journal_intel",
               "gaia_intel", "eckharttv_intel", "chopra_intel",
               "sound_cloud_spiritual", "patreon_spiritual",
               # --- professional_niche_intel.py: 15 niche professional networking arms ---
               "xing_intel", "viadeo_intel", "alignable_deep_intel",
               "bark_deep_intel", "experts_exchange_intel", "codeproject_intel",
               "dzone_intel", "infoq_intel", "techrepublic_intel",
               "smashing_magazine_intel", "css_tricks_intel", "uxdesign_intel",
               "product_hunt_deep_intel", "indie_hackers_intel", "betalist_intel",
               # --- podcast_media_intel.py: 15 podcast/video/audio media arms ---
               "anchor_fm_intel", "buzzsprout_intel", "spreaker_intel",
               "transistorfm_intel", "castos_intel", "captivate_intel",
               "libsyn_intel", "podchaser_intel", "listen_notes_intel",
               "podcast_index_intel", "vimeo_deep_intel", "dailymotion_intel",
               "rumble_intel", "odysee_intel", "bitchute_intel",
               # --- nonprofit_activism_intel.py: 15 nonprofit/activism/charity arms ---
               "idealist_intel", "volunteermatch_intel", "globalgiving_intel",
               "crowdrise_intel", "justgiving_intel", "virgin_money_giving_intel",
               "razoo_intel", "rally_intel", "causes_intel",
               "actblue_intel", "fundly_intel", "mightycause_intel",
               "charity_navigator_intel", "guidestar_intel", "causeiq_intel",
               # --- indian_subcontinent_intel.py: 10 missing arms (5 already registered above) ---
               "chingari_intel", "roposo_intel", "internshala_intel", "iimjobs_intel",
               "glassdoor_india_intel", "indiamart_intel", "quora_india_intel",
               "scroll_in_intel", "the_wire_intel", "ndtv_intel",
               # --- film_entertainment_intel.py: 15 film/TV/anime/entertainment arms ---
               "imdb_intel", "letterboxd_intel", "icheckmovies_intel",
               "filmaffinity_intel", "trakt_tv_intel", "simkl_intel",
               "animeplanet_intel", "myanimelist_intel", "anilist_intel",
               "anidb_intel", "kitsu_intel", "criticker_intel",
               "metacritic_intel", "rotten_tomatoes_intel", "fandango_intel",
               # --- crypto_social_intel.py: 15 crypto/DeFi/Web3 arms ---
               "bitfinex_intel", "kucoin_intel", "crypto_twitter_intel",
               "nansen_intel", "dune_intel", "flipside_intel",
               "huobi_intel", "bybit_intel", "okx_intel",
               # african_middleeast_intel
               "nairaland_intel", "jiji_intel", "jumia_intel", "konga_intel",
               "olx_nigeria_intel", "bayt_intel", "naukrigulf_intel", "wuzzuf_intel",
               "waseet_intel", "dubizzle_intel", "souq_intel",
               # --- productivity_tools_intel.py: 15 productivity/SaaS platform arms ---
               "airtable_intel", "monday_intel", "asana_intel",
               "basecamp_intel", "trello_intel", "zapier_intel", "hubspot_intel",
               "salesforce_intel", "zendesk_intel", "freshdesk_intel", "intercom_intel",
               "clickup_intel", "typeform_intel", "pipedrive_intel"]

NAME_ARMS = ["wikidata", "wikipedia", "opensanctions", "orcid", "openalex",
             "semantic_scholar", "huggingface", "dorks", "bio_dorks",
             "mastodon_search", "bluesky_name", "brave", "email_hunter", "data_broker",
             "whois_pivot", "username_permutation", "corporate_intel", "academic_search",
             "appstore_lookup", "email_pattern_gen", "webmention_search",
             "google_scholar", "quora_profile", "glassdoor_intel",
             "internet_archive_deep", "linkedin_company", "image_dorks",
             "academia_platforms", "podcast_rss", "email_header_intel",
             "github_deep_search", "people_search", "email_provider_intel",
             "image_search", "corporate_registry", "geo_intel", "email_deep",
             "workplace_intel", "academic_deep", "journalist_intel",
             "people_intel", "llm_enrichment",
             "people_search_deep", "academic_intel", "name_intel",
             "public_records_intel", "academic_network_intel",
             "public_record_deep", "political_donation_intel",
             # --- genealogy_ancestry_intel.py: genealogy arms also run on name seeds ---
             "ancestry_intel", "findagrave_intel", "familysearch_intel",
             "geni_intel", "wikitree_intel", "myheritage_intel",
             "werelate_intel", "fold3_intel", "newspapers_com_intel",
             "archives_gov_intel", "chronicling_america_intel",
             "gramps_intel", "irishgenealogy_intel", "geneanet_intel",
             "rootsweb_intel",
             # --- academic_publisher_intel.py: search-based academic arms run on name seeds ---
             "dryad_intel", "academia_edu_intel", "pubpeer_intel",
             "nih_reporter_intel", "springer_intel", "wiley_intel", "plos_intel"]
DOMAIN_ARMS = ["crtsh", "rdap", "urlscan", "internetdb", "hackertarget", "dns_recon",
               "corporate_intel", "social_links", "crt_email", "domain_advanced",
               "domain_emails", "linkedin_company", "dns_history", "domain_threat_intel",
               "whois_deep", "ssl_certificate", "internet_archive_deep", "corporate_registry",
               "domain_footprint", "domain_registration", "domain_subdomain",
               "dns_pivot", "domain_cert", "domain_history",
               "domain_pivot", "osint_dorker", "email_domain_intel",
               "wayback_intel", "tech_stack_intel", "domain_deep",
               "certificate_intel", "threat_intel", "domain_pivot2",
               "domain_deep_intel", "iot_intel", "domain_history_intel",
               "email_infra_intel",
               # --- fintech_analyst_intel.py: 13 arms ---
               "seeking_alpha_intel",
               "motley_fool_intel",
               "investopedia_intel",
               "tradingview_deep_intel",
               "stocktwits_intel",
               "marketwatch_intel",
               "coingecko_deep_intel",
               "coinmarketcap_intel",
               "messari_intel",
               "morning_star_intel",
               "bloomberg_intel",
               "forbes_intel",
               "yahoo_finance_intel",
               # --- tech_media_intel.py: 13 arms ---
               "techcrunch_intel",
               "the_verge_intel",
               "wired_intel",
               "ars_technica_intel",
               "engadget_intel",
               "gizmodo_intel",
               "mit_tech_review_intel",
               "zdnet_intel",
               "computerworld_intel",
               "infoworld_intel",
               "ieee_spectrum_intel",
               "science_daily_intel",
               "new_scientist_intel",
               # --- book_author_intel.py: 13 book/author/fiction platform arms ---
               "goodreads_deep_intel", "librarything_intel", "leafmarks_intel",
               "wattpad_deep_intel", "royal_road_intel", "fanfiction_net_intel",
               "archiveofourown_intel", "inkitt_intel", "tapas_intel",
               "webtoons_intel", "amazon_author_intel", "smashwords_intel",
               "draft2digital_intel",
               # --- legal_professional_intel.py: 15 legal/court/professional licensing arms ---
               "avvo_intel", "martindale_intel", "findlaw_intel",
               "justia_intel", "law_com_intel", "above_law_intel",
               "lexology_intel", "courtlistener_intel", "recap_intel",
               "casetext_intel", "patent_full_intel", "trademark_intel",
               "open_secrets_pac_intel", "npi_intel", "license_intel",
                # --- real_estate_intel.py: 13 arms ---
                "zillow_intel", "trulia_intel", "realtor_com_intel", "redfin_intel", "apartments_intel", "loopnet_intel", "costar_intel", "biggerpockets_intel", "curbed_intel", "point2homes_intel", "rightmove_intel", "zoopla_intel", "domain_com_au_intel",
                # --- medical_health_intel.py: 13 arms ---
                "healthgrades_intel", "zocdoc_intel", "doximity_intel", "ratemds_intel", "vitals_intel", "webmd_intel", "patients_like_me_intel", "iherb_intel", "examine_intel", "practo_intel", "medscape_intel", "allnurses_intel", "pharmacy_intel",
                # --- sports_analytics_intel.py: 13 arms ---
                "fivethirtyeight_intel", "the_athletic_intel", "bleacher_report_intel", "sports_reference_intel", "basketball_ref_intel", "pro_football_ref_intel", "baseball_ref_intel", "hockey_ref_intel", "fbref_intel", "understat_intel", "sofascore_intel", "whoscored_intel", "transfermarkt_intel",
                # --- russian_easteurope_intel.py: 15 Russian/Eastern European platform arms ---
                "vk_intel", "ok_ru_deep_intel", "mail_ru_intel", "yandex_zen_intel",
                "habr_intel", "pikabu_intel", "dtf_intel", "vc_ru_intel",
                "spark_ru_intel", "freelancehunt_intel", "work_ua_intel", "dou_ua_intel",
                "djinni_intel", "robota_ua_intel", "telegram_intel",
                # --- southeast_asian_intel.py: 15 Southeast Asian platform arms ---
                "tokopedia_intel", "bukalapak_intel", "shopee_intel", "lazada_intel",
                "carousell_intel", "kaskus_intel", "loket_intel", "grab_intel",
                "foodpanda_intel", "mudah_intel", "iproperty_intel", "pantip_intel",
                "wongnai_intel", "tiki_vn_intel", "sendo_intel",
                # --- alt_social_intel ---
                "signal_intel", "matrix_org_intel", "element_io_intel", "wire_intel", "threema_intel", "minds_intel", "gettr_intel", "truth_social_intel", "rumble_profile_intel", "clouthub_intel", "spreely_intel", "franksocial_intel",
                # --- fashion_beauty_intel ---
                "lookbook_intel", "chicisimo_intel", "fashionista_intel", "vogue_intel", "harpers_bazaar_intel", "elle_intel", "refinery29_intel", "net_a_porter_intel", "hypebeast_intel", "hypebae_intel", "highsnobiety_intel", "complex_intel", "depop_intel", "poshmark_intel", "thredup_intel",
                # --- motorsport_sim_intel ---
                "iracingsim_intel", "rf2_intel", "assetto_corsa_intel", "motorsport_games_intel", "dirt_rally_intel",
                "gran_turismo_intel", "forza_intel", "nascar_intel", "indycar_intel", "f1_forum_intel",
                "autosport_intel", "speedhive_intel", "pitskill_intel", "simresults_intel", "traxion_intel",
                # --- tabletop_rpg_intel.py: 15 tabletop RPG/board game/miniature wargaming arms ---
                "bgg_intel", "rpggeek_intel", "dnd_beyond_intel", "roll20_intel", "foundry_intel",
                "fantasy_grounds_intel", "dmsguild_intel", "drivethrurpg_intel", "warhammerworld_intel",
                "bolter_intel", "dakkadakka_intel", "tga_intel", "reddit_rpg_intel",
                "critical_role_intel", "nerdist_intel",
                # --- data_science_intel ---
                "paperswithcode_intel", "wandb_intel", "roboflow_intel", "colab_intel", "datahub_intel", "data_world_intel", "mode_analytics_intel", "hex_intel", "deepnote_intel", "observable_intel", "neptune_ai_intel", "mlflow_intel", "towards_data_science_intel",
                # --- outdoor_adventure_intel.py: 15 outdoor/climbing/hiking/skiing arms ---
                "mountain_project_intel", "theCrag_intel", "summit_post_intel",
                "peakbagger_deep_intel", "hikr_org_intel", "gaiagps_intel",
                "outdooractive_intel", "trailhead_intel", "backcountry_intel",
                "rei_intel", "bivouac_intel", "snowbrains_intel",
                "powder_intel", "surfline_intel", "gripped_intel",
                # --- photo_sharing_intel.py: 15 photo sharing/photography community arms ---
                "fivehundredpx_intel", "flickr_deep_intel", "smugmug_intel",
                "zenfolio_intel", "photo_net_intel", "onex_intel", "gurushots_intel",
                "lomography_intel", "dpreview_intel", "photographytalk_intel",
                "digitalrev_intel", "pixelz_intel", "gopro_intel", "dji_intel", "natgeo_intel",
                # --- music_dj_intel ---
                "djtechtools_intel", "splice_intel", "landr_intel", "soundbetter_intel",
                # --- hr_recruiting_intel.py: 15 HR/recruiting/talent/job platform arms ---
                "toptal_intel", "indeed_profile_intel", "hired_intel", "angel_list_intel",
                "dice_intel", "monster_intel", "ziprecruiter_intel", "glassdoor_profile_intel",
                "linkedin_recruiter_intel", "behance_work_intel", "portfolio_box_intel",
                "coroflot_intel", "creativepool_intel", "carbonmade_intel", "about_me_intel",
                # --- genealogy_dna_intel.py: 15 genealogy/ancestry/DNA arms ---
                "ancestry_intel", "findagrave_intel", "wikitree_intel", "familysearch_intel",
                "geni_intel", "myheritage_intel", "werelate_intel", "billiongraves_intel",
                "geneanet_intel", "gramps_intel", "chronicling_intel", "fold3_intel",
                "newspapers_intel", "archives_intel", "familyecho_intel",
                # --- food_cooking_intel ---
                "bon_appetit_intel", "food_network_intel", "tasty_intel", "yummly_intel", "spoonacular_intel", "tripadvisor_food_intel",
                # --- home_diy_intel ---
                "architectural_digest_intel", "design_milk_intel", "dezeen_intel", "archdaily_intel", "freshome_intel", "instructables_intel", "hackaday_intel", "adafruit_intel", "thingiverse_intel", "printables_intel", "cults3d_intel",
                # --- mental_health_intel ---
                "betterhelp_intel", "talkspace_intel", "psychologytoday_intel", "therapist_intel", "goodtherapy_intel", "calm_intel", "headspace_intel", "happify_intel", "moodfit_intel", "sanvello_intel", "youper_intel", "woebot_intel", "resilience_intel", "nami_intel", "verywellmind_intel",
                # --- gig_freelance_intel.py: 15 gig economy / freelance marketplace arms ---
                "upwork_intel", "fiverr_intel", "freelancer_intel", "guru_intel",
                "designs99_intel", "designcrowd_intel", "peopleperhour_intel", "envato_intel",
                "creative_market_intel", "redbubble_intel", "society6_intel", "threadless_intel",
                "zazzle_intel", "etsy_intel", "amazon_handmade_intel"]
HEAVY_ARMS = ["wmn", "sherlock", "maigret"]
DORK_ARMS = {"social_dorks", "brave_dorks", "dorks"}
URL_ARMS = ["scrape_url", "url_seed_handler", "url_seed_deep", "url_intel", "pinterest_deep_intel"]
IP_ARMS = ["ip_intel", "ip_geolocation", "internet_identity", "ip_intel_deep", "ip_intel_deep2", "iot_intel", "geospatial_intel", "ip_deep_intel"]
ARMS_FOR = {"handle": HANDLE_ARMS, "name": NAME_ARMS, "domain": DOMAIN_ARMS,
            "email": EMAIL_ARMS, "phone": ["phone_meta", "truecaller", "phone_deep", "phone_intel", "phone_carrier_intel", "phone_deep2", "phone_deep_intel", "phone_lookup_intel", "phone_social_intel", "phone_number_intel", "phone_carrier_lookup", "whatsapp_intel"],
            "url": URL_ARMS, "ip": IP_ARMS}

MAX_JOBS = 120
PAGE_RESERVE = 10.0
# Budget scales to 240s; render at 230 leaves 10s for the person reading.
RENDER_AT = 230.0

# What an arm needs, declared, so a default slice cannot cut it in half. Measured: the
# registration check answers in about 25s, and the dork arms make several requests plus
# verification. A sweep sets its own grant inside the job; the slice must not be shorter.
#
# user_scanner gets no slice of its own: it gets whatever is left of the run. It is one
# job, it is the biggest account source there is, and it has its own 200s internal timeout.
# A 34s slice was cutting it on slow runs, and because its findings are the whole
# registration list, one cut costs every one of those lines at once - a loss that looks
# random rather than explainable. Everything else keeps its protected slice.
SLICE_OF = {"user_scanner": float("inf"), "holehe": float("inf"),
            "social_analyzer": float("inf"), "maigret": float("inf"),
            "nexfil": float("inf"), "socialscan": float("inf"),
            "osrf": float("inf"), "deep_dorks": float("inf"),
            "data_broker": float("inf"), "specialist": float("inf")}
DORK_SLICE = 25.0
HEAVY_SLICE = 45.0
# The constants above are sized for the 82s clock the engine was measured on. A longer
# budget must lengthen them or the extra seconds just feed the lanes that already finish
# first; it must not shorten them either, or a 90s run loses sweeps it used to finish.
SLICE_SCALE_AT = 82.0
SLICE_SCALE_MAX = 1.45


def _slice_scale(sched_seconds: float) -> float:
    return max(1.0, min(SLICE_SCALE_MAX, float(sched_seconds) / SLICE_SCALE_AT))


def _handle_from_email(email: str) -> str:
    local = (email.split("@")[0] or "").strip().lower().split("+")[0]
    return local if len(local) >= 3 else ""


def _host(url: str) -> str:
    from urllib.parse import urlsplit
    try:
        h = (urlsplit(str(url or "")).hostname or "").lower()
    except Exception:
        return ""
    if h.startswith("www."):
        h = h[4:]
    return h if "." in h else ""


def link_nodes(node_label: str, claims) -> list:
    """Profile links as graph leads: (kind, value, url) for each one worth following.

    A profile that publishes a homepage names a domain; one that publishes a linked account
    names a handle. Both are leads - the page is the evidence that the link is there, not
    evidence that the account is this person's - so they carry the profile url and stay
    unconfirmed until something independent confirms them.
    """
    out = []
    for field, value, url in claims:
        v = " ".join(str(value or "").split()).strip()
        if not v:
            continue
        if field == "history" and v.lower().startswith("homepage "):
            host = _host(v.split(None, 1)[1] if " " in v else "")
            if host:
                out.append(("domain", host, url))
        elif field == "social" and " " not in v and 2 <= len(v) < 40:
            out.append(("handle", v.lstrip("@"), url))
    return out


def _evidence_for(finding, module: str, seed_type: str) -> Evidence:
    """One finding, as evidence: the url it came from and whether the source keys on it."""
    # Keyed to the address means: an arm that was asked about the address itself found
    # this, so the address is what it answers to. That is the same rule ingest uses to
    # decide a handle is the subject's own, and it is why one such finding is enough.
    keyed = seed_type == "email"
    return Evidence(source=str(getattr(finding, "source", "") or module),
                    url=str(getattr(finding, "url", "") or ""),
                    snippet=str(getattr(finding, "snippet", "") or ""),
                    email_keyed=keyed)


async def investigate(email: str, budget: float = 90.0, emit=None, on_progress=None,
                      include_adult: bool = False, deep: bool = False,
                      seed_kind: str = "email", seed_url: str = "",
                      seed_platform: str = "") -> Dossier:
    """Run the whole investigation and return the dossier.

    seed_kind can be "email", "handle", "url", "phone", "domain", "name".
    seed_url: when seeding from a URL, the original URL â€” used to pre-confirm the
    handle so the proof gate fires on the first platform-specific source.
    """
    emit = emit or on_progress or (lambda *a, **k: None)
    email = (email or "").strip()
    b = Budget(seconds=max(20.0, float(budget)))
    b.reserve("pages", PAGE_RESERVE)
    legacy = LeadGraph(max_nodes=120, max_depth=3, fanout=12)
    inv = Investigation(seed=email)
    # The queue's clock is the run's clock minus the reserves. A scheduler that can spend
    # the last second leaves the page reading with nothing, which is exactly how the old
    # pipeline lost its fields; here the reserves are subtracted before the first job runs.
    from .budget import Budget as _B
    render_at = min(b.seconds, RENDER_AT)
    sched_seconds = max(10.0, render_at - PAGE_RESERVE)
    scale = _slice_scale(sched_seconds)
    sched_budget = _B(seconds=sched_seconds, started_at=b.started_at)
    sched = Scheduler(sched_budget, max_workers=6, floor=1.5,
                      slice_seconds=15.0 * scale, min_slice=5.0, max_per_node=3,
                      on_progress=lambda arm, state, node: emit(arm, state, node))
    queued = set()          # (node label, arm) already asked
    expanded = {"handle": 0, "name": 0, "domain": 0}   # nodes of each kind asked about
    heavy_launched = {"done": False}

    async with Client(timeout=12.0) as client:
        ctx = WorkerContext(client=client, ledger=inv.claims, graph=legacy,
                            deadline=b.started_at + b.seconds, emit=emit,
                            include_adult=bool(include_adult))
        # Seed node: for email we also add the local-part handle as a guess.
        # For handle/url/phone/domain/name seeds we start from that node directly.
        actual_seed_kind = seed_kind if seed_kind in KINDS else "email"
        seed = inv.add(actual_seed_kind, email, why="the seed", confidence=0.95)
        # For URL seeds: the user provided the platform URL directly â€” that counts as one
        # confirmed source so a single platform arm can satisfy the proof gate.
        # Marking the seed handle as email_keyed lets any single arm finding prove it.
        if seed_url and actual_seed_kind == "handle":
            seed.add("handle", email,
                     Evidence(source="seed_url", url=seed_url,
                              snippet=seed_platform + " profile url provided by user",
                              email_keyed=True))
            ctx.email_keyed_handles.add(email.strip().lower())
            # Pre-add account claim with seed URL as email-keyed proof.
            # Prints even if the platform arm is blocked; a later arm adds the 2nd source.
            if seed_platform:
                from ..workers.taxonomy import section_field as _sf
                from ..identity.claim import Proof as _Proof
                _section = _sf(seed_platform, bool(include_adult))
                if _section:
                    inv.claims.add(_section,
                                   seed_platform.capitalize() + ": " + email,
                                   _Proof(source="seed_url", url=seed_url,
                                          snippet=seed_platform + " profile url",
                                          evidence="email_keyed"))
        # For email seeds, derive a handle from the local part as a low-confidence guess
        local = _handle_from_email(email) if actual_seed_kind == "email" else ""
        guess = inv.add("handle", local, why="email local part", parent=seed.label,
                        confidence=0.7) if local else None

        def enqueue(node, arms, why="", discount=1.0):
            specs = specs_for(arms, node.kind)
            for spec in specs:
                key = (node.label, spec.name)
                if key in queued or len(queued) >= MAX_JOBS:
                    continue
                queued.add(key)
                sched.add(Job(node=node.label, arm=spec.name,
                              run=_make_job(ctx, inv, node, spec, emit),
                              score=prior(spec.name) * discount,
                              domain=domain_of(spec.name),
                              slice=DORK_SLICE * scale if spec.name in DORK_ARMS
                              else SLICE_OF.get(spec.name, 0.0)))

        def _make_job(ctx, inv, node, spec, emit):
            async def job():
                res = await spec.fn(ctx.client, node.value)
                if spec.name in DORK_ARMS:
                    names = [c.value for c in inv.claims.claims("full_name")]
                    kept, dropped = await verify_findings(
                        ctx, getattr(res, "findings", []) or [], node.value,
                        names=names, email=email)
                    if res is not None:
                        res.findings = kept
                    if dropped:
                        emit("verify", spec.name, str(len(kept)) + " kept, " +
                             str(len(dropped)) + " dropped")
                hits = ingest(ctx, node.value, spec.name, res, seed_type=node.kind)
                _record(inv, node, spec.name, res, node.kind)
                return hits
            return job

        def _record(inv, node, module, res, seed_type):
            """Every finding becomes a node with its evidence. This is what the graph spreads on."""
            for f in (getattr(res, "findings", []) or []):
                data = f.data or {}
                cls = str(data.get("class") or "")
                if f.kind == "account":
                    handle = str(handle_of(f) or data.get("value") or "").strip().lstrip("@")
                    if not handle:
                        continue
                    why = str(platform_of(f) or module) + " account for " + node.value
                    child = inv.add("handle", handle, why=why, parent=node.label,
                                    confidence=float(getattr(f, "confidence", 0.5) or 0.5))
                    child.add("handle", handle, _evidence_for(f, module, seed_type))
                elif cls == "name" and str(data.get("value") or "").strip():
                    name = str(data["value"]).strip()
                    child = inv.add("name", name, why=module + " named " + node.value,
                                    parent=node.label, confidence=0.6)
                    child.add("name", name, _evidence_for(f, module, seed_type))

        def _expand():
            """Turn newly confirmed nodes into new jobs. This is the only expansion path.

            A name is the one lead that may be looked up before it is confirmed: a name is a
            search key, not a line, and what the arms find still has to pass the gate. Every
            other kind has to be confirmed first, so a guess never spends the clock.
            """
            for n in inv.frontier(("email", "handle", "name", "domain", "phone")):
                parent = inv.nodes.get(n.parent)
                if not may_expand(n, expanded, parent_confirmed=bool(parent and parent.confirmed())):
                    n.expanded = True
                    continue
                arms = ARMS_FOR.get(n.kind, [])
                if not arms:
                    n.expanded = True
                    continue
                if n.kind in expanded:
                    expanded[n.kind] += 1
                n.expanded = True
                enqueue(n, arms, discount=1.0 if n.confirmed() else LEAD_DISCOUNT)
                if n.kind == "handle":
                    _profile_job(n)
                    _heavy_job(n)

        def _profile_job(node):
            key = (node.label, "profiles")
            if key in queued:
                return
            queued.add(key)

            async def job():
                before = {(c.field, c.value) for f in inv.claims.fields()
                          for c in inv.claims.claims(f)}
                n = await enrich_profiles(ctx, node.value,
                                          email_keyed=node.value.lower() in ctx.email_keyed_handles)
                fresh = [(c.field, c.value, (c.urls() or [""])[0])
                         for f in inv.claims.fields() for c in inv.claims.claims(f)
                         if (c.field, c.value) not in before]
                for kind, value, url in link_nodes(node.label, fresh):
                    child = inv.add(kind, value, why="link on " + node.label,
                                    parent=node.label, confidence=0.6)
                    child.add(kind, value, Evidence(source="profiles", url=url,
                                                    snippet="published on " + node.value,
                                                    email_keyed=False))
                emit("profiles", node.value, str(n) + " field claims")
                return int(n or 0)
            sched.add(Job(node=node.label, arm="profiles", run=job, score=0.8, domain="personal"))

        def _heavy_job(node):
            if heavy_launched["done"]:
                return
            heavy_launched["done"] = True
            for arm in HEAVY_ARMS:
                spec = specs_for([arm], "handle")
                if not spec:
                    continue
                s = spec[0]
                key = (node.label, s.name)
                if key in queued:
                    continue
                queued.add(key)

                async def job(s=s, node=node):
                    if not ctx.keyed_avatars:
                        # The images this run can key an account to: the address's Gravatar
                        # and the avatar of every handle proved from it. Fetched once, and
                        # only when a sweep is about to produce candidates to match them to.
                        ctx.keyed_avatars = await keyed_avatars(ctx, email,
                                                               ctx.email_keyed_handles)
                    # A sweep has its own connection pool and its own published deadline.
                    # Without the grant it self-deadlines at 280s and one sweep arm can
                    # outlive the whole run - measured, the first migration run overran an
                    # 80s budget by 40s because of exactly this.
                    # Capped well below the run, not at it: a sweep that is allowed to use
                    # everything leaves the page reading and the last hops with nothing,
                    # which is the bug the old pipeline had. Measured: an uncapped grant
                    # here made an 80s run end at 89s with zero fields read.
                    g = max(6.0, min(HEAVY_SLICE * scale, sched_budget.available() - 2.0))
                    async with Client(timeout=12.0) as own:
                        await run_specs(ctx, [s], node.value, grant=g,
                                        deadline=time.time() + g, client=own, grace=3.0)
                    res = ctx.results.get(s.name)
                    names = [c.value for c in inv.claims.claims("full_name")]
                    kept, dropped = await verify_findings(
                        ctx, getattr(res, "findings", []) or [], node.value,
                        names=names, email=email)
                    if res is not None:
                        res.findings = kept
                    if dropped:
                        emit("verify", s.name, str(len(kept)) + " kept, " +
                             str(len(dropped)) + " dropped")
                    hits = ingest(ctx, node.value, s.name, res, seed_type="handle")
                    _record(inv, node, s.name, res, "handle")
                    return hits
                sched.add(Job(node=node.label, arm=s.name, run=job, score=prior(s.name),
                              domain="social", slice=HEAVY_SLICE * scale))

        # The seed's own arms start immediately; the local-part handle is a guess, so it
        # waits until something proves a handle rather than sweeping a guess for 60 seconds.
        enqueue(seed, EMAIL_ARMS)
        _expand()
        if guess is not None and guess.confirmed():
            _expand()

        # The loop: run the queue, and whenever it drains, look at the graph again. A job
        # that confirmed something has already added its nodes, so this is where the
        # wildfire continues from.
        for _round in range(6):
            out = await sched.run()
            before = len(queued)
            _expand()
            if len(queued) == before or sched_budget.expired(2.0):
                break
        emit("run", "queue", str(out.get("done")) + " jobs, " + str(len(queued)) + " queued")

        # Page reading gets its reserve, so it happens even when the sweeps ran long.
        n_fields = 0
        try:
            n_fields = await attach_page_fields(ctx, limit=12)
        except Exception as exc:
            emit("pages", "skipped", type(exc).__name__)

        # Harvest social links found on profile pages (Instagram/LinkedIn etc. linked from GitHub).
        # attach_page_fields writes them as account_field "platform:handle|links=url1,url2".
        # We pick them up here while the client is still live, then immediately probe each one.
        _SOCIAL_HOSTS = {
            "instagram.com": "instagram", "twitter.com": "twitter", "x.com": "twitter",
            "tiktok.com": "tiktok", "linkedin.com": "linkedin", "t.me": "telegram",
            "youtube.com": "youtube", "reddit.com": "reddit", "snapchat.com": "snapchat",
            "github.com": "github", "gitlab.com": "gitlab", "medium.com": "medium",
            "twitch.tv": "twitch", "pinterest.com": "pinterest", "bsky.app": "bluesky",
        }
        # Arm names for direct platform probes (handle â†’ one specific arm)
        _PLATFORM_ARM = {
            "instagram": "instagram_advanced_intel", "twitter": "twitter_profile",
            "tiktok": "tiktok_advanced_intel", "snapchat": "snapchat_profile",
            "telegram": "telegram_profile", "youtube": "youtube_profile",
            "reddit": "reddit_profile", "medium": "medium_profile",
            "twitch": "twitch_profile", "pinterest": "pinterest_profile",
            "github": "github", "gitlab": "gitlab",
            "linkedin": "linkedin_name_intel", "bluesky": "bluesky_profile",
        }

        def _handle_from_social_url(url: str):
            from urllib.parse import urlsplit
            try:
                p = urlsplit(url.strip())
                raw_host = (p.hostname or "").lower()
                # strip any subdomain prefix (www, in, m, etc.) â†’ use last two labels
                parts = raw_host.split(".")
                host = ".".join(parts[-2:]) if len(parts) >= 2 else raw_host
                platform = _SOCIAL_HOSTS.get(host, "")
                if not platform:
                    return "", ""
                segs = [s.lstrip("@") for s in p.path.strip("/").split("/")
                        if s and s.lstrip("@").lower() not in ("in", "pub", "u", "user", "add")]
                handle = segs[0] if segs else ""
                return handle, platform
            except Exception:
                return "", ""

        new_social_handles = []  # (handle, platform, source_url) discovered from profile links
        for c in inv.claims.claims("account_field"):
            val = str(c.value or "")
            if "|links=" not in val:
                continue
            links_part = val.split("|links=", 1)[1]
            for lnk in re.split(r",\s*", links_part):
                lnk = lnk.strip()
                if not lnk.startswith("http"):
                    continue
                hdl, plt = _handle_from_social_url(lnk)
                if not hdl or len(hdl) < 2:
                    continue
                label = "handle:" + hdl.lower()
                if label not in inv.nodes:
                    try:
                        child = inv.add("handle", hdl,
                                        why=plt + " link on profile page",
                                        parent=seed.label,
                                        confidence=0.80)
                        child.add("handle", hdl,
                                  Evidence(source="profile_page", url=lnk,
                                           snippet="linked from github profile",
                                           email_keyed=True))
                        new_social_handles.append((hdl, plt, lnk))
                    except Exception:
                        pass

        # Quick second pass: directly probe each newly discovered social handle.
        if new_social_handles and b.available() > 2.0:
            social_jobs = []
            for hdl, plt, src_url in new_social_handles:
                arm_name = _PLATFORM_ARM.get(plt, "")
                if not arm_name:
                    continue
                arm_specs = specs_for([arm_name], "handle")
                if not arm_specs:
                    continue
                spec = arm_specs[0]
                node = inv.nodes.get("handle:" + hdl.lower())
                if node is None:
                    continue

                async def _probe(hdl=hdl, plt=plt, src_url=src_url, spec=spec, node=node):
                    try:
                        res = await spec.fn(ctx.client, hdl)
                        # Mark handle as email-keyed: it was discovered from an email-keyed
                        # profile (e.g. LinkedIn URL in GitHub bio), so its findings pass
                        # the proof gate without needing a 2nd independent source.
                        keyset = getattr(ctx, "email_keyed_handles", None)
                        if keyset is not None:
                            keyset.add(hdl.strip().lstrip("@").lower())
                        hits = ingest(ctx, hdl, spec.name, res, seed_type="handle")
                        _record(inv, node, spec.name, res, "handle")
                        emit(spec.name, hdl, str(hits) + " hits from " + plt + " link")
                        return hits
                    except Exception:
                        return 0

                social_jobs.append(_probe())

            if social_jobs:
                timeout_left = max(2.0, min(25.0, b.available() - 1.0))
                try:
                    await asyncio.wait_for(
                        asyncio.gather(*social_jobs, return_exceptions=True),
                        timeout=timeout_left)
                except asyncio.TimeoutError:
                    pass

    # LLM disambiguation: when >3 unconfirmed handle candidates exist for the seed,
    # ask the model to rank them so the top candidates verify first on the next run.
    # Fires at most once, never blocks the dossier.
    _llm_calls = 0
    _llm_tokens = 0
    try:
        from ..llm import rank_candidates, usage_report as _lr
        unconfirmed = [n for n in inv.nodes.values()
                       if n.kind == "handle" and not n.confirmed()]
        if len(unconfirmed) > 3:
            candidates = []
            for n in unconfirmed[:20]:
                evs = list(n._evidence.values())[:1]
                snippet = evs[0].snippet if evs else ""
                candidates.append({"platform": "handle", "url": "", "snippet": snippet,
                                    "label": n.label})
            ranked = rank_candidates(email, candidates)
            # Re-order unconfirmed: bump top-3 confidence so scheduler tries them first
            for i, c in enumerate(ranked[:3]):
                n = inv.nodes.get(c.get("label", ""))
                if n:
                    n.confidence = max(n.confidence, 0.85 - i * 0.05)
        u = _lr()
        _llm_calls = u["llm_calls"]
        _llm_tokens = u["llm_tokens"]
    except Exception:
        pass

    elapsed = round(b.spent(), 1)
    gaps = list(sched.gaps)
    meta = {"elapsed": elapsed, "jobs": out.get("done"), "queued": len(queued),
            "graph": inv.stats(), "ledger": inv.claims.stats(), "gaps": gaps,
            "expanded": dict(expanded),
            "eta": out.get("eta"), "fields_read": n_fields,
            "domains": out.get("lanes"),
            "cut": out.get("cut"), "node_seconds": out.get("nodes"),
            "yield": {k: round(v["hits"] / v["seconds"], 3)
                      for k, v in (out.get("arms") or {}).items() if v["seconds"]},
            "budget": b.to_dict(),
            "llm_calls": _llm_calls, "llm_tokens": _llm_tokens}
    return Dossier.from_investigation(inv, seed_email=email, meta=meta)





