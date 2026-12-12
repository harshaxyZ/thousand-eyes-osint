"""Which domain owns which arm, and what a node is worth asking.

The brief asks for four domain workers - personal, social, job and education, biodata - and
for them to run in parallel rather than in a queue. That only works if every arm belongs to
exactly one domain, so this module is the single place that decides, and a test fails if an
arm is ever added without one. An orphaned arm is an arm that silently stops running.

The priors below are starting scores for the scheduler, not a fixed order: each one is a
statement about how often an arm has paid off per second it costs, and the scheduler
replaces them with measured numbers as soon as the run has any.
"""

from __future__ import annotations

DOMAINS = ("personal", "social", "work", "biodata")

# One arm, one domain. The domain is who the work is for, not what it costs.
ARM_DOMAIN = {
    # personal: who the person is, in their own words and in the public record
    "wikidata": "personal", "wikipedia": "personal", "opensanctions": "personal",
    "orcid": "personal", "openalex": "personal", "semantic_scholar": "personal",
    "social_dorks": "personal", "dorks": "personal", "bio_dorks": "personal",
    "brave": "personal", "mastodon_search": "personal", "bluesky_name": "personal",
    "crtsh": "personal", "rdap": "personal", "urlscan": "personal",
    "internetdb": "personal", "hackertarget": "personal", "wayback": "personal",
    # social: the accounts, one per platform
    "github": "social", "keybase": "social", "bluesky": "social", "mastodon": "social",
    "hackernews": "social", "telegram": "social", "reddit": "social", "steam": "social",
    "lichess": "social", "devto": "social", "codeberg": "social", "namemc": "social",
    "chess_com": "social", "wmn": "social", "sherlock": "social", "maigret": "social",
    "instagram": "social", "twitter_profile": "social", "tiktok_profile": "social",
    "snapchat_profile": "social", "telegram_profile": "social", "youtube_profile": "social",
    "reddit_profile": "social", "medium_profile": "social", "twitch_profile": "social",
    "pinterest_profile": "social", "scrape_url": "personal",
    "social_analyzer": "social",
    "maigret": "social",
    "linkedin_deep": "work", "reddit_deep": "social", "spotify_deep": "social",
    "github_orgs": "work", "github_repos_stats": "work",
    "wayback": "personal", "wayback_profile": "personal",
    "github_social_graph": "work", "reddit_activity": "social",
    "truecaller": "personal",
    "paste_search": "biodata",
    "nexfil": "social", "socialscan": "biodata",
    "osrf": "social",
    "deep_dorks": "personal",
    "email_hunter": "work",
    "data_broker": "biodata",
    "github_search": "work",
    "telegram_deep": "social",
    "pypi_npm": "work",
    "specialist": "social",
    "dns_recon": "personal",
    "bio_fingerprint": "personal",
    "ip_intel": "personal",
    "news_dorks": "personal",
    "whois_pivot": "personal",
    "gmail_osint": "personal",
    "github_extended": "social",
    "avatar_search": "social",
    "stackoverflow_deep": "social",
    "medium_deep": "social",
    "fediverse_search": "social",
    "google_maps_reviews": "personal",
    "phone_deep": "personal",
    "paste_intel": "biodata",
    "activity_clock": "personal",
    "username_permutation": "personal",
    "breach_timeline": "biodata",
    "corporate_intel": "work",
    "hackernews_deep": "social",
    "bluesky_deep": "social",
    "github_commits": "social",
    "pkg_author": "work",
    "cms_author": "social",
    "leetcode_profile": "social",
    "gaming_deep": "social",
    "academic_search": "work",
    "gravatar_osint": "biodata",
    "social_links": "social",
    "telegram_channel": "social",
    "appstore_lookup": "work",
    "wayback_email": "personal",
    "crt_email": "personal",
    "youtube_deep": "social",
    "instagram_osint": "social",
    "tiktok_deep": "social",
    "linkedin_public": "work",
    "email_pattern_gen": "work",
    "spotify_artist": "social",
    "pinterest_deep": "social",
    "twitch_deep": "social",
    "webmention_search": "personal",
    "github_sponsors": "work",
    "keybase_proofs": "social",
    "email_header_analysis": "biodata",
    "gitlab_extended": "work",
    "bitbucket_profile": "work",
    "devto_profile": "social",
    "stackoverflow_deep": "work",
    "medium_profile": "personal",
    "product_hunt": "work",
    "npm_extended": "work",
    "instagram_graph": "social",
    "tumblr_profile": "personal",
    "quora_profile": "biodata",
    "github_advanced": "work",
    "google_scholar": "work",
    "snapchat_profile": "social",
    "reddit_advanced": "social",
    "discord_lookup": "social",
    "telegram_advanced": "social",
    "domain_advanced": "work",
    "vimeo_profile": "personal",
    "flickr_profile": "personal",
    "strava_lookup": "personal",
    "chess_profiles": "personal",
    "glassdoor_intel": "work",
    "design_platforms": "personal",
    "music_platforms": "personal",
    "sports_identity": "personal",
    "tryhackme_htb": "work",
    "wellfound_profile": "work",
    "github_org_intel": "work",
    "mastodon_deep": "social",
    "huggingface_deep": "work",
    "github_pages_intel": "personal",
    "internet_archive_deep": "personal",
    "peerlist_profile": "work",
    "email_intel_advanced": "personal",
    "pinterest_deep": "personal",
    "roblox_gaming": "social",
    "telegram_username_search": "social",
    "domain_emails": "work",
    "linkedin_company": "work",
    "image_dorks": "personal",
    "cashapp_venmo": "personal",
    "academia_platforms": "work",
    "github_contributions": "work",
    "dns_history": "personal",
    "social_follower_intel": "social",
    "phone_intel": "personal",
    "substack_ghost": "social",
    "replit_codepen": "work",
    "artstation_deviantart": "social",
    "linktree_bio": "personal",
    "calendly_intel": "work",
    "kick_odysee": "social",
    "freecodecamp_credly": "work",
    "ens_web3": "personal",
    "indiehackers_lobsters": "social",
    "etsy_gumroad": "personal",
    "vk_regional": "social",
    "podcast_rss": "personal",
    "domain_threat_intel": "work",
    "opensea_nft": "personal",
    "people_search": "personal",
    "github_gist_intel": "social",
    "url_seed_handler": "personal",
    "document_dorks": "work",
    "gaming_identity": "social",
    "music_publishing": "social",
    "whois_deep": "work",
    "email_header_intel": "personal",
    "dating_platforms": "personal",
    "professional_networks": "work",
    "cloud_storage_intel": "social",
    "cv_resume_intel": "work",
    "ip_geolocation": "personal",
    "handle_cross_check": "social",
    "instagram_deep": "social",
    "twitter_deep": "social",
    "github_advanced2": "work",
    "ssl_certificate": "work",
    "github_deep_search": "work",
    "telegram_advanced2": "social",
    "linkedin_intel": "work",
    "tiktok_intel": "social",
    "youtube_deep": "social",
    "dns_history": "work",
    "reddit_deep": "social",
    "email_provider_intel": "personal",
    "strava_fitness": "personal",
    "devto_hashnode": "work",
    "image_search": "personal",
    "npm_pypi_intel": "work",
    "pinterest_intel": "social",
    "internet_archive_deep": "social",
    "discord_intel": "social",
    "corporate_registry": "work",
    "geo_intel": "personal",
    "email_deep": "personal",
    "phone_deep": "personal",
    "image_dorks": "social",
    "payment_intel": "personal",
    "osint_frameworks": "social",
    "mastodon_handle_deep": "social",
    "bluesky_deep": "social",
    "telegram_groups_intel": "social",
    "github_actions_intel": "work",
    "domain_footprint": "work",
    "email_validation_deep": "personal",
    "leetcode_codeforces": "work",
    "github_commits_deep": "work",
    "rss_feed_intel": "social",
    "instagram_threads": "social",
    "email_breach_intel": "personal",
    "handle_history": "personal",
    "cv_intel": "work",
    "domain_registration": "work",
    "telegram_bot_intel": "social",
    "email_account_intel": "personal",
    "github_org_deep": "work",
    "phone_carrier_intel": "personal",
    "workplace_intel": "work",
    "apple_developer_intel": "work",
    "internet_identity": "work",
    "github_stars_intel": "social",
    "newsletter_intel": "social",
    "academic_deep": "biodata",
    "image_intel": "personal",
    "domain_subdomain": "work",
    "email_header_deep": "personal",
    "social_media_archive": "social",
    "product_intel": "social",
    "forum_intel": "social",
    "dns_pivot": "work",
    "github_ecosystem": "social",
    "breach_intel_deep": "personal",
    "url_seed_deep": "personal",
    "gaming_deep2": "social",
    "music_deep": "social",
    "domain_cert": "work",
    "handle_permute": "personal",
    "financial_intel": "social",
    "journalist_intel": "biodata",
    "osint_aggregator": "social",
    "dossier_builder": "personal",
    "dating_deep": "personal",
    "telegram_deep2": "social",
    "domain_history": "work",
    "llm_enrichment": "personal",
    "llm_profile_scraper": "social",
    "llm_profile_extractor": "personal",
    "llm_bio_extractor": "personal",
    "llm_breach_extractor": "biodata",
    "people_intel": "personal",
    "instagram_deep2": "social",
    "tiktok_deep2": "social",
    "email_domain_intel": "personal",
    "osint_dorker": "personal",
    "github_social_intel": "work",
    "twitter_social_intel": "social",
    "reddit_social_intel": "social",
    "linkedin_deep": "work",
    "github_email_extractor": "work",
    "domain_pivot": "work",
    "email_permutation_intel": "personal",
    "paste_deep": "biodata",
    "wayback_intel": "social",
    "github_advanced3": "work",
    "fediverse_deep": "social",
    "namecheck_deep": "social",
    "email_intel_deep": "personal",
    "people_search_deep": "personal",
    "ip_intel_deep": "work",
    "blog_intel": "social",
    "tech_stack_intel": "work",
    "npm_deep": "work",
    "academic_intel": "work",
    "social_graph_intel": "social",
    "osint_frameworks_deep": "social",
    "dossier_deep": "personal",
    "image_reverse_intel": "social",
    "handle_cross_intel": "social",
    "telegram_intel_deep": "social",
    "crunchbase_intel": "work",
    "discord_intel": "social",
    "github_contributions_intel": "work",
    "email_breach_intel": "biodata",
    "youtube_deep": "social",
    "pinterest_deep": "social",
    "domain_deep": "work",
    "twitch_deep": "social",
    "music_intel": "social",
    "gaming_intel": "social",
    "forum_intel": "social",
    "portfolio_intel": "social",
    "osint_aggregator": "personal",
    "location_intel": "personal",
    "advertising_intel": "work",
    "email_provider_intel": "personal",
    "groq_deep_enrichment": "personal",
    "certificate_intel": "work",
    "threat_intel": "work",
    "github_deep2": "work",
    "instagram_deep3": "social",
    "twitter_deep2": "social",
    "name_intel": "personal",
    "deepweb_intel": "biodata",
    "photo_intel": "social",
    "corporate_intel2": "work",
    "wayback_deep": "social",
    "github_code_search": "biodata",
    "email_dns_intel": "work",
    "tiktok_deep3": "social",
    "reddit_deep2": "social",
    "linkedin_deep2": "work",
    "phone_deep2": "personal",
    "faceit_intel": "social",
    "link_aggregator_intel": "social",
    "newsletter_intel": "social",
    "jobboard_intel": "work",
    "ip_intel_deep2": "personal",
    "rss_intel": "social",
    "domain_pivot2": "work",
    "volunteer_intel": "social",
    "crypto_intel": "social",
    "public_records_intel": "personal",
    "academic_network_intel": "work",
    "data_broker_deep": "personal",
    "art_platform_intel": "social",
    "travel_intel": "personal",
    "music_platform_intel": "social",
    "devops_intel": "work",
    "influencer_intel": "social",
    "fediverse_intel": "social",
    "handle_variation_intel": "social",
    "email_account_intel": "personal",
    "gaming_intel": "social",
    "forum_intel": "social",
    "domain_deep_intel": "work",
    "social_sharing_intel": "social",
    "dating_app_intel": "personal",
    "professional_intel": "work",
    "location_intel": "personal",
    "email_provider_intel": "personal",
    "namecheck_intel": "social",
    "newsletter_deep_intel": "social",
    "opensource_intel": "work",
    "social_graph_deep": "social",
    "iot_intel": "work",
    "alt_social_intel": "social",
    "regional_social_intel": "social",
    "hobby_intel": "social",
    "public_record_deep": "personal",
    "email_forensics": "personal",
    "telegram_deep_intel": "social",
    "instagram_deep4": "social",
    "geospatial_intel": "personal",
    "crypto_deep_intel": "work",
    "snapchat_deep_intel": "social",
    "medium_deep_intel": "social",
    "youtube_deep_intel": "social",
    "tiktok_deep4": "social",
    "pinterest_deep_intel": "social",
    "quora_intel": "social",
    "url_intel": "personal",
    "photo_sharing_intel": "social",
    "video_platform_intel": "social",
    "music_streaming_intel": "social",
    "sports_intel": "social",
    "podcast_intel": "social",
    "developer_identity_intel": "work",
    "food_intel": "social",
    "ecommerce_intel": "social",
    "education_intel": "work",
    "gov_records_intel": "personal",
    "domain_history_intel": "work",
    "financial_intel": "work",
    "healthcare_intel": "work",
    "career_intel": "work",
    "newsletter_creator_intel": "social",
    "review_intel": "social",
    "web3_intel": "work",
    "ai_platform_intel": "work",
    "gaming_deep_intel": "social",
    "community_intel": "social",
    "regional_social_intel": "social",
    "dating_intel": "personal",
    "volunteer_nonprofit_intel": "social",
    "portfolio_intel": "work",
    "email_infra_intel": "work",
    "linktree_intel": "social",
    "username_search_intel": "social",
    "startup_intel": "work",
    "public_exposure_intel": "personal",
    "ip_deep_intel": "work",
    "paste_intel": "work",
    "art_design_intel": "social",
    "journalism_media_intel": "work",
    "fitness_intel": "personal",
    "travel_intel": "personal",
    "qa_forum_intel": "social",
    "livestream_intel": "social",
    "legal_intel": "work",
    "music_artist_intel": "social",
    "photo_meta_intel": "social",
    "political_intel": "work",
    "software_registry_intel": "work",
    "certification_intel": "work",
    "finance_trading_intel": "work",
    "federated_intel": "social",
    "micro_blogging_intel": "social",
    "devops_intel": "work",
    "encyclopedia_intel": "personal",
    "media_aggregation_intel": "social",
    "podcast_intel": "social",
    "marketplace_intel": "social",
    "academic_intel": "work",
    "sports_intel": "social",
    "food_recipe_intel": "social",
    "gov_records_intel": "personal",
    "people_search_intel": "personal",
    "phone_deep_intel": "biodata",
    "people_search_intel": "personal",
    "link_aggregator_deep_intel": "social",
    "exposure_aggregator_intel": "biodata",
    "photo_platform_intel": "social",
    "writing_blogging_intel": "social",
    "gaming_platform_intel": "social",
    "professional_network_intel": "work",
    "domain_deep_intel": "work",
    "email_deep_pivot_intel": "biodata",
    "handle_cross_platform_intel": "social",
    "app_developer_intel": "work",
    "social_activism_intel": "social",
    "startup_ecosystem_intel": "work",
    "health_wellness_intel": "social",
    "document_intel": "work",
    "regional_platform_intel": "social",
    "creator_economy_intel": "social",
    "newsletter_platform_intel": "social",
    "dating_social_intel": "personal",
    "ecommerce_seller_intel": "social",
    "travel_location_intel": "personal",
    "finance_crypto_intel": "work",
    "volunteer_nonprofit_intel": "social",
    "music_artist_intel": "social",
    "fitness_sports_intel": "personal",
    "diy_maker_intel": "social",
    "language_learning_intel": "personal",
    "architecture_design_intel": "work",
    "parenting_family_intel": "personal",
    "activist_legal_intel": "work",
    "gaming_esports_intel": "social",
    "journalism_media_intel": "work",
    "photography_visual_intel": "social",
    "tech_forum_intel": "work",
    "crowdfunding_intel": "work",
    "realworld_identity_intel": "work",
    "video_streaming_intel": "social",
    "dating_app_intel": "personal",
    "science_research_intel": "work",
    "political_civic_intel": "work",
    "coding_challenge_intel": "work",
    "homeservices_intel": "work",
    "anime_manga_intel": "social",
    "book_reading_intel": "personal",
    "sports_athlete_intel": "social",
    "photography_stock_intel": "work",
    "food_culinary_intel": "personal",
    "mental_health_intel": "work",
    "startup_funding_intel": "work",
    "legal_court_intel": "work",
    "gaming_achievement_intel": "social",
    "academia_scholar_intel": "work",
    "podcast_audio_intel": "social",
    "elearning_course_intel": "work",
    "community_forum_intel": "social",
    "domain_blogger_intel": "social",
    "art_design_intel": "social",
    "finance_investing_intel": "work",
    "tech_news_intel": "work",
    "open_data_intel": "work",
    "wellness_fitness_intel": "personal",
    "music_production_intel": "social",
    "localized_social_intel": "social",
    "professional_cert_intel": "work",
    "gaming_tabletop_intel": "social",
    "genealogy_heritage_intel": "personal",
    "maker_tools_intel": "social",
    "collab_project_intel": "work",
    "final_sweep_intel": "social",
    "maker_tools_link": "social",
    "phone_discovery_intel": "biodata",
    "phone_lookup_intel": "biodata",
    "people_search_intel": "biodata",
    "phone_social_intel": "biodata",
    "email_phone_pivot": "biodata",
    "open_data_email": "work",
    "india_social_intel": "social",
    "entertainment_tracking_intel": "social",
    "freelance_marketplace_intel": "work",
    "competitive_coding_intel": "work",
    "speaker_conference_intel": "work",
    "video_alt_intel": "social",
    "japanese_platform_intel": "social",
    "open_corporate_intel": "work",
    "instagram_deep_intel": "social",
    "instagram_advanced_intel": "social",
    "tiktok_advanced_intel": "social",
    "linkedin_name_intel": "work",
    "job_history_intel": "work",
    "pastebin_intel": "biodata",
    "social_proof_intel": "social",
    "academic_research_intel": "work",
    "huggingface_intel": "work",
    "replit_intel": "work",
    "peerlist_intel": "work",
    "opensea_web3_intel": "social",
    "wattpad_bookshelf_intel": "social",
    "matrix_fediverse_intel": "social",
    "india_identity_intel": "biodata",
    "google_account_intel": "biodata",
    "data_broker_intel": "biodata",
    "real_phone_finder": "biodata",
    "phone_carrier_lookup": "biodata",
    "whatsapp_intel": "biodata",
    "phone_number_intel": "biodata",
    "chess_deep_intel": "social",
    "letterboxd_intel": "social",
    "gig_economy_intel": "work",
    "coding_platform_intel": "work",
    "gravatar_full_intel": "biodata",
    "email_account_discovery": "social",
    "hibp_breach_intel": "biodata",
    "xon_breach_detail": "biodata",
    "dehashed_intel": "biodata",
    "intelx_intel": "biodata",
    "breachdirectory_intel": "biodata",
    "truecaller_intel_new": "personal",
    "sync_me_intel": "personal",
    "callerid_intel": "personal",
    "pipl_intel": "personal",
    "whitepages_phone_intel": "personal",
    "news_media_intel": "social",
    "tech_community_intel": "work",
    "identity_verification_intel": "personal",
    "document_sharing_intel": "social",
    "lifestyle_interest_intel": "social",
    "breach_exposure_intel": "biodata",
    "paste_leak_intel": "biodata",
    "dark_patterns_intel": "biodata",
    "social_media_account_check": "social",
    "real_identity_pivot": "biodata",
    "google_dork_intel": "personal",
    "darkweb_surface_intel": "biodata",
    "mass_account_checker": "social",
    "phone_from_email_intel": "biodata",
    "social_graph_account_intel": "social",
    "goodreads_intel": "social",
    "travel_nomad_intel": "personal",
    "music_deep_intel": "social",
    "knowledge_sharing_intel": "work",
    "niche_social_intel": "social",
    "ecommerce_seller_deep_intel": "social",
    "portfolio_site_intel": "work",
    "review_intel_deep": "work",
    "phone_from_email_intel": "biodata",
    "social_graph_account_intel": "social",
    "breach_exposure_intel": "biodata", "paste_leak_intel": "biodata",
    "dark_patterns_intel": "biodata", "social_media_account_check": "social",
    "real_identity_pivot": "personal", "google_dork_intel": "personal",
    "speedrun_gaming_intel": "social",
    "crypto_web3_intel": "social",
    "dev_community_intel": "work",
    "art_design_intel": "social",
    "music_production_intel": "social",
    "video_streaming_intel": "social",
    "academic_research_intel": "work",
    "finance_investing_intel": "work",
    "diy_maker_intel": "social",
    "gaming_platform_intel": "social",
    "wellness_health_intel": "social",
    "elearning_cert_intel": "work",
    "regional_social_intel": "social",
    "professional_network_intel": "work",
    "sports_fitness_intel": "social",
    "language_learning_intel": "social",
    "crowdfunding_intel": "social",
    "photography_intel": "social",
    "news_blogging_intel": "work",
    "book_reading_intel": "social",
    "food_cooking_intel": "social",
    "dating_social_intel": "social",
    "finance_intel": "personal",
    "art_creative_intel": "social",
    "real_estate_intel": "work",
    "legal_public_intel": "personal",
    "podcast_host_intel": "social",
    "open_source_intel": "work",
    "volunteer_nonprofit_intel": "social",
    "location_checkin_intel": "social",
    "education_email_intel": "work",
    "volunteering_intel": "social",
    "local_community_intel": "social",
    "professional_networking_intel": "work",
    "cryptocurrency_intel": "social",
    "podcast_platforms_intel": "social",
    "political_donation_intel": "personal",
    "job_posting_intel": "work",
    "gaming_esports_deep_intel": "social",
    "professional_learning_intel": "work",
    "anime_manga_intel": "social",
    "startup_entrepreneur_intel": "work",
    "political_civic_intel": "personal",
    "sports_reference_intel": "social",
    "lifestyle_fashion_intel": "social",
    "github_extended_intel": "work",
    "travel_booking_intel": "social",
    "volunteer_service_intel": "social",
    "genealogy_heritage_intel": "personal",
    "emailrep": "biodata", "recovery_probe": "biodata", "holehe": "biodata",
    "darkweb_surface_intel": "biodata", "mass_account_checker": "social",
    "phone_from_email_intel": "biodata", "social_graph_account_intel": "social",
    "pwned_password": "biodata", "circadian": "personal", "ransomware": "work",
    "ahmia": "biodata", "naver": "personal", "yandex_reverse": "personal",
    "brave_dorks": "personal", "searx": "personal", "companies_house": "work",
    "sec_fulltext": "work", "gleif": "work", "gdelt": "personal", "courtlistener": "work",
    # work: what they do and where, code and employment
    "github_commits": "work", "gitlab": "work", "npm": "work", "dockerhub": "work",
    "stackexchange": "work", "huggingface": "work", "hackerone": "work",
    "hackerrank": "work", "hackerearth": "work", "freelancer": "work",
    # biodata: the address itself, and what leaked with it
    "gravatar": "biodata", "pgp": "biodata", "keyserver": "biodata",
    "mail_posture": "biodata", "user_scanner": "biodata", "phone_meta": "biodata",
    "hudsonrock": "biodata", "xposedornot": "biodata",
    "xposedornot_analytics": "biodata", "leakcheck": "biodata",
    "discord_community_intel": "social",
    "email_header_intel": "biodata",
    "username_variation_intel": "social",
    "newsletter_intel": "social",
    "domain_registration_intel": "work",
    "app_store_intel": "work",
    "github_org_intel": "work",
    "npm_package_intel": "work",
    "twitter_advanced_intel": "social",
    "snapchat_intel": "social",
    "pinterest_deep_intel2": "social",
    # --- New 8 arms ---
    "india_identity_intel_new": "biodata",
    "whatsapp_intel": "biodata",
    "phone_carrier_lookup": "biodata",
    "real_phone_finder": "biodata",
    "google_account_intel": "biodata",
    "data_broker_intel": "biodata",
    "pastebin_intel": "biodata",
    "social_proof_intel": "social",
    # New modules: replit, huggingface, opensea/web3, peerlist, matrix/fediverse, wattpad/fanfic, academic research, job history
    "replit_intel": "work",
    "huggingface_intel": "work",
    "opensea_web3_intel": "social",
    "peerlist_intel": "work",
    "matrix_fediverse_intel": "social",
    "wattpad_bookshelf_intel": "social",
    "job_history_intel": "work",
    "username_intelligence": "personal",
    # --- New 8 professional identity arms ---
    "glassdoor_deep_intel": "work",
    "crunchbase_person_intel": "work",
    "angellist_intel": "work",
    "naukri_deep_intel": "work",
    "stackoverflow_deep_intel": "work",
    "producthunt_intel": "work",
    "hashnode_intel": "social",
    "dev_to_intel": "work",
    # --- New 10 social media deep intel arms ---
    "discord_deep_intel": "social",
    "behance_intel": "social",
    "substack_intel": "social",
    "mastodon_intel": "social",
    "flickr_intel": "social",
    "vk_intel": "social",
    "telegram_channel_intel": "social",
    # --- New 8 platform arms ---
    "chess_gaming_intel": "social",
    "spotify_deep_intel": "social",
    "steam_gaming_intel": "social",
    "strava_intel": "personal",
    "yelp_intel": "personal",
    "tripadvisor_intel": "personal",
    "mega_account_check": "social",
    # --- 3 high-priority breach/dark-web arms ---
    "darkweb_mention_intel": "biodata",
    "credential_exposure_intel": "biodata",
    "paste_full_intel": "biodata",
    # --- url_proof_enricher / email_to_profile_linker: confirms real profile URLs ---
    "url_proof_enricher": "social",
    "email_to_profile_linker": "social",
    # --- gaming platforms deep ---
    "faceit_intel": "social", "speedrun_com_intel": "social",
    "itch_io_intel": "social", "backloggd_intel": "social",
    "psnprofiles_intel": "social", "retroachievements_intel": "social",
    "myanimelist_intel": "social", "letterboxd_intel": "social",
    "trakt_tv_intel": "social", "goodreads_intel": "social",
    "producthunt_intel": "social", "indiehackers_intel": "social",
    "wellfound_intel": "social",
    # --- creative platforms ---
    "vsco_intel": "social", "deviantart_intel": "social",
    "artstation_intel": "social", "behance_intel": "social",
    "dribbble_intel": "social", "redbubble_intel": "social",
    "patreon_intel": "social", "ko_fi_intel": "social",
    "gumroad_intel": "social", "soundcloud_deep_intel": "social",
    "bandlab_intel": "social", "musescore_intel": "social",
    "substack_intel": "social", "ghost_blog_intel": "social",
    "linktree_intel": "social", "carrd_intel": "social",
    # --- developer registry arms ---
    "crates_io_deep": "work", "hex_pm_intel": "work",
    "nuget_intel": "work", "rubygems_intel": "work",
    "codewars_intel": "work", "exercism_intel": "work",
    "duolingo_intel": "social", "coursera_intel": "work",
    "kaggle_intel": "work", "stackoverflow_teams_intel": "work",
    # --- dorking arms: Bing/DDG/Google/social dork engines ---
    "bing_dork_engine": "personal",
    "duckduckgo_dork": "personal",
    "google_dork": "personal",
    "social_dork_deep": "personal",
    "dorks_aggregator": "personal",
    # --- fitness and sports arms ---
    "strava_deep": "social", "alltrails_intel": "social",
    "mapmyrun_intel": "social", "komoot_intel": "social",
    "cycling_analytics_intel": "social", "runkeeper_intel": "social",
    "chess_deep_lookup": "social", "fide_chess_intel": "social",
    # --- Travel platforms ---
    "tripadvisor_intel": "social", "couchsurfing_intel": "social",
    "nomadlist_intel": "social", "polarsteps_intel": "social",
    "inatgo_intel": "social", "travelblog_intel": "social",
    # --- Regional social platforms ---
    "vk_intel": "social", "ok_ru_intel": "social",
    "weibo_intel": "social", "xing_intel": "work",
    "taringa_intel": "social", "mix_intel": "social",
    "flipboard_intel": "social", "diaspora_intel": "social",
    # --- Writing and publishing arms ---
    "medium_deep_intel": "social", "wattpad_intel": "social",
    "fanfiction_net_intel": "social", "ao3_intel": "social",
    "scribblehub_intel": "social", "royal_road_intel": "social",
    "goodreads_deep_intel": "social", "librarything_intel": "social",
    "bookwyrm_intel": "social",
    # --- Tech community arms ---
    "lobsters_intel": "work", "tildes_intel": "work",
    "fosstodon_intel": "social", "codenewbie_intel": "work",
    "showwcase_intel": "work", "daily_dev_intel": "work",
    "hashnode_deep_intel": "work", "codenewbie_podcast_intel": "work",
    "sourceforge_intel": "work",
    # --- Photography and visual arms ---
    "five_hundred_px_intel": "social", "flickr_deep_intel": "social",
    "unsplash_intel": "social", "pixabay_intel": "social",
    "pexels_intel": "social", "viewbug_intel": "social",
    "smugmug_intel": "social", "imgur_deep_intel": "social",
    # --- Food and lifestyle arms ---
    "allrecipes_intel": "social", "food_com_intel": "social",
    "tastebook_intel": "social", "myfitnesspal_intel": "social",
    "cronometer_intel": "social", "vivino_intel": "social",
    "untappd_intel": "social",
    # --- Crypto and blockchain identity arms ---
    "mirror_xyz_intel": "work", "farcaster_deep_intel": "social",
    "lens_protocol_intel": "social", "etherscan_profile_intel": "work",
    "coingecko_intel": "work", "opensea_deep_intel": "work",
    "gitcoin_intel": "work",
    # --- Academic and research arms ---
    "academia_edu_intel": "work", "researchgate_intel": "work",
    "mendeley_intel": "work", "semantic_scholar_deep": "work",
    "arxiv_author_intel": "work", "pubmed_author_intel": "work",
    "ieee_xplore_intel": "work",
    # --- Music platform deep arms ---
    "lastfm_deep": "social", "spotify_profile_intel": "social",
    "bandcamp_intel": "social", "audiomack_intel": "social",
    "reverbnation_intel": "social", "mixcloud_intel": "social",
    "jamendo_intel": "social", "genius_deep_intel": "social",
    # --- Volunteer and nonprofit arms ---
    "github_sponsors_intel": "work", "open_collective_intel": "work",
    "change_org_intel": "social", "crowdfunding_intel": "social",
    "indiegogo_intel": "social", "volunteermatch_intel": "social",
    # --- Forum and community arms ---
    "reddit_deep_intel": "social", "quora_deep_intel": "social",
    "stackexchange_intel": "work", "stackexchange_meta_intel": "work",
    "wikipedia_editor_intel": "work", "discourse_meta_intel": "work",
    "lemmy_intel": "social", "hackernews_deep_intel": "work",
    # --- Paste site arms ---
    "psbdmp_intel": "personal", "pastebin_public_intel": "personal",
    "ghostbin_intel": "personal", "rentry_intel": "personal",
    "github_gist_intel": "work", "hastebin_intel": "personal",
    # --- Security and hacker community arms ---
    "hackerone_intel": "work", "bugcrowd_intel": "work",
    "intigriti_intel": "work", "ctftime_intel": "work",
    "vulnhub_intel": "work", "exploit_db_intel": "work",
    "securitytrails_intel": "work", "shodan_intel": "work",
    # --- Streaming and entertainment arms ---
    "youtube_deep_intel": "social", "twitch_deep_intel": "social",
    "tiktok_deep_intel": "social", "kick_intel": "social",
    "rumble_intel": "social", "odysee_intel": "social",
    "dailymotion_intel": "social", "vimeo_deep_intel": "social",
    # --- Milestone arms (messaging + social) ---
    "pinterest_deep_intel": "social", "snapchat_intel": "social",
    "telegram_deep": "social", "discord_profile_intel": "social",
    "whatsapp_business_intel": "personal", "line_intel": "social",
    # --- Government and public records arms ---
    "opensanctions_intel": "personal", "ofac_sdn_intel": "personal",
    "uk_companies_house_intel": "work", "indian_mca_intel": "work",
    "eu_vat_intel": "work", "fec_donor_intel": "personal",
    # --- App store and developer arms ---
    "google_play_intel": "work", "apple_developer_intel": "work",
    "f_droid_intel": "work", "chrome_webstore_intel": "work",
    "firefox_addons_intel": "work", "npm_deep_intel": "work",
    "pypi_intel": "work",
    # --- Domain analysis and DNS intel arms ---
    "crtsh_intel": "work", "shodan_host_intel": "work",
    "virustotal_domain_intel": "work", "urlscan_intel": "work",
    "bgpview_intel": "work", "who_is_intel": "work",
    # --- Social analytics and link-in-bio arms ---
    "linktree_intel": "social", "beacons_intel": "social",
    "later_media_intel": "social", "campsite_intel": "social",
    "bio_link_intel": "social", "allmylinks_intel": "social",
    "carrd_intel": "social", "about_me_intel": "social",
    "gravatar_intel": "personal", "keybase_intel": "personal",
    # --- Professional networks arms ---
    "speakerdeck_intel": "work", "slideshare_intel": "work",
    "sessionize_intel": "work", "lanyrd_intel": "work",
    "papercall_intel": "work", "crunchbase_intel": "work",
    "angel_list_intel": "work", "producthunt_intel": "work",
    "indiehackers_intel": "work", "makerlog_intel": "work",
    # --- URL shortener intel arms ---
    "bitly_intel": "personal", "rebrandly_intel": "personal",
    "shortio_intel": "personal", "cutt_ly_intel": "personal",
    "tinyurl_intel": "personal",
    # --- Data broker intel arms ---
    "pipl_intel": "personal", "spokeo_intel": "personal",
    "whitepages_intel": "personal", "intelius_intel": "personal",
    "peekyou_intel": "personal", "radaris_intel": "personal",
    "beenverified_intel": "personal", "truepeoplesearch_intel": "personal",
    # --- Email deep intel arms ---
    "hunter_io_intel": "personal", "emailrep_intel": "personal",
    "snov_io_intel": "personal", "mailboxvalidator_intel": "personal",
    "gravatar_email_deep": "personal", "fullcontact_intel": "personal",
    # --- Phone deep intel arms ---
    "numverify_intel": "personal", "phoneinfoga_intel": "personal",
    "twilio_carrier_intel": "personal", "phonevalidator_intel": "personal",
    "sync_me_intel": "personal", "truecaller_intel": "personal",
    # --- Image search intel arms ---
    "google_images_intel": "personal", "tineye_intel": "personal",
    "yandex_images_intel": "personal", "bing_images_intel": "personal",
    "google_lens_intel": "personal", "pimeyes_intel": "personal",
    # --- Network privacy intel arms ---
    "ipapi_intel": "personal", "proxycheck_intel": "personal",
    "tor_exit_intel": "personal", "cloudflare_radar_intel": "work",
    "greynoise_intel": "personal", "ipwhois_intel": "personal",
    # --- Gaming identity intel arms ---
    "steamspy_intel": "social", "faceit_intel": "social",
    "esea_intel": "social", "op_gg_intel": "social",
    "tracker_gg_intel": "social", "aternos_intel": "social",
    "namemc_intel": "social",
    # --- Startup and tech ecosystem arms ---
    "techcrunch_intel": "work", "ycombinator_intel": "work",
    "f6s_intel": "work", "startupschool_intel": "work",
    "founder_institute_intel": "work", "github_sponsors_deep_intel": "work",
    "devpost_intel": "work", "angel_co_startup_intel": "work",
    # --- Dark web mention monitor arms ---
    "intelx_public_intel": "personal", "psbdmp_deep_intel": "personal",
    "leakix_deep_intel": "personal", "dehashed_public_intel": "personal",
    "raidforums_archive_intel": "personal",
    "have_i_been_pwned_intel": "personal", "xposedornot_intel": "personal",
    # --- Gaming platform arms (new) ---
    "riot_games": "social",
    "battle_net": "social",
    "epic_games": "social",
    "ubisoft_connect": "social",
    "gog_galaxy": "social",
    "itch_io_deep": "social",
    "faceit_deep": "social",
    "chess_deep": "social",
    "speedrun_com": "social",
    "gamertag_lookup": "social",
    # --- Fitness / health arms (new) ---
    "strava_athlete": "personal",
    "garmin_connect": "personal",
    "mapmyrun": "personal",
    "alltrails": "personal",
    "polarsteps": "personal",
    "wikiloc": "personal",
    "couchsurfing": "personal",
    # --- Entertainment tracking arms (new) ---
    "goodreads": "social",
    "letterboxd": "social",
    "trakt_tv": "social",
    "simkl": "social",
    "myanimelist": "social",
    "tripadvisor_profile": "personal",
    # --- Developer registry arms (new) ---
    "cargo_crates": "work",
    "nuget_profile": "work",
    "rubygems": "work",
    "hex_pm": "work",
    "packagist": "work",
    # --- Social platform arms (new) ---
    "producthunt": "work",
    "indiehackers": "social",
    "angel_co": "work",
    "wellfound": "work",
    "mastodon_social": "social",
    "bluesky_deep_v2": "social",
    "threads_deep": "social",
    "bereal_profile": "social",
    "vsco": "social",
    "tumblr_deep": "social",
    "deviantart_deep": "social",
    "artstation_deep": "social",
    # --- Creator economy arms (new) ---
    "behance_deep": "social",
    "dribbble_deep": "social",
    "fiverr_deep": "work",
    "upwork_deep": "work",
    "etsy_shop": "social",
    "redbubble": "social",
    "patreon_deep": "social",
    "ko_fi": "social",
    "buymeacoffee": "social",
    "gumroad": "social",
    "substack_deep": "social",
    "ghost_blog": "social",
    # --- Music platform arms (new) ---
    "soundcloud_deep": "social",
    "audiomack": "social",
    "jamendo": "social",
    "musescore": "social",
    "bandlab": "social",
    # --- Crypto / NFT arms (new) ---
    "etherscan_ens": "social",
    "opensea": "social",
    "rarible": "social",
    # --- Regional / fediverse arms (new) ---
    "vk_deep": "social",
    "rumble_deep": "social",
    "odysee_deep": "social",
    "kick_deep": "social",
    "minds_deep": "social",
    "mewe_deep": "social",
    "diaspora_deep": "social",
    "pixelfed_deep": "social",
    "peertube_deep": "social",
    "lemmy_deep": "social",
    "kbin_deep": "social",
    # --- Dating platform arms (new) ---
    "okcupid_deep": "personal",
    "zoosk_deep": "personal",
    "plenty_of_fish": "personal",
    "match_deep": "personal",
    # --- Food / lifestyle arms (new) ---
    "yelp_deep": "personal",
    "untappd_deep": "social",
    "vivino_deep": "social",
    "ratebeer_deep": "social",
    "strava_club": "personal",
    # --- Professional platforms (new) ---
    "xing_profile": "work",
    "researchgate_deep": "work",
    "academia_edu": "work",
    "speakerdeck_deep": "work",
    "sessionize_deep": "work",
    "slideshare_deep": "work",
    "about_me_deep": "personal",
    "gravatar_profile": "biodata",
    # --- Developer package registry arms (new 150-arm batch) ---
    "crates_io_deep": "work", "nuget_gallery": "work", "rubygems_deep": "work",
    "hex_packages": "work", "maven_central": "work", "conda_forge": "work",
    "pub_dev": "work",
    # --- Education platform arms ---
    "coursera_profile": "work", "edx_profile": "work", "udemy_profile": "work",
    "khan_academy": "social", "duolingo_profile": "social", "codecademy_profile": "work",
    "codewars_profile": "work", "exercism_profile": "work", "brilliant_org": "work",
    "pluralsight_profile": "work",
    # --- Crypto / blockchain social arms ---
    "opensea_profile": "social", "rarible_user": "social", "foundation_app": "social",
    "zora_profile": "social", "lens_protocol": "social", "farcaster_profile": "social",
    "coinmarketcap_user": "social", "etherscan_ens_deep": "social",
    # --- Art / creative platform arms ---
    "artfol_profile": "social", "cara_app": "social", "newgrounds_user": "social",
    "inkblot_art": "social", "redbubble_deep": "social", "society6_shop": "social",
    "zazzle_shop": "social", "spreadshirt": "social",
    # --- Professional network deep arms ---
    "toptal_profile": "work", "hired_profile": "work", "contra_profile": "work",
    "malt_profile": "work", "coroflot_profile": "work", "designhill_designer": "work",
    # --- Gaming tracker platform arms ---
    "ign_user": "social", "gamespot_user": "social", "destructoid_user": "social",
    "backloggd": "social", "howlongtobeat": "social", "giantbomb_user": "social",
    "raptr_profile": "social", "exophase": "social", "psn_profiles_deep": "social",
    "truetrophies": "social", "trueachievements": "social", "retroachievements": "social",
    # --- Music / audio deep arms ---
    "setlist_fm": "social", "discogs_profile": "social", "rateyourmusic": "social",
    "musicbrainz_user": "social", "allmusic_artist": "social", "genius_user": "social",
    # --- Local places / community arms ---
    "yelp_user": "personal", "foursquare_user": "personal", "zomato_user": "personal",
    "tripadvisor_member": "personal", "airbnb_user": "personal",
    # --- Misc link / bio page arms ---
    "about_me_profile": "personal", "linktree_deep": "social", "taplink": "social",
    "carrd_site": "personal", "notion_public": "personal", "bio_link": "social",
    "beacons_ai": "social", "milkshake_app": "social",
    # --- dating social intel arms (dating_social_intel.py) ---
    "okcupid_social_intel": "social", "pof_social_intel": "social",
    "hinge_social_intel": "social", "coffee_meets_bagel_intel": "social",
    "zoosk_social_intel": "social", "bumble_social_intel": "social",
    "eharmony_social_intel": "social", "match_social_intel": "social",
    "badoo_social_intel": "social", "her_social_intel": "social",
    # --- pets & animals intel arms (pets_animals_intel.py) ---
    "rover_intel": "social", "petfinder_intel": "social",
    "thecatsite_intel": "social", "bringfido_intel": "social",
    "dogforum_intel": "social", "akc_intel": "social",
    "petcoach_intel": "social", "petmd_intel": "social",
    # --- parenting & family intel arms (parenting_family_intel.py) ---
    "babycenter_intel": "social", "whattoexpect_intel": "social",
    "thebump_intel": "social", "netmums_intel": "social",
    "mumsnet_intel": "social", "cafemom_intel": "social",
    "mothering_intel": "social", "babble_intel": "social",
    # --- language learning intel arms (language_learning_intel.py) ---
    "duolingo_social_intel": "social", "hellotalk_intel": "social",
    "tandem_intel": "social", "italki_intel": "social",
    "clozemaster_intel": "social", "busuu_intel": "social",
    "lingq_intel": "social", "memrise_intel": "social",
    "duolingo_intel": "social", "anki_shared_intel": "social",
    "pons_intel": "social", "hello_talk_intel": "social",
    "preply_intel": "social",
    # --- wellness_mindfulness_intel.py ---
    "headspace_intel": "personal", "calm_intel": "personal",
    "insight_timer_intel": "personal", "habitica_intel": "personal",
    "streaks_intel": "personal", "bereal_intel": "social",
    "notion_intel": "work", "obsidian_publish_intel": "work",
    "roam_research_intel": "work", "logseq_intel": "work",
    "goodreads_intel": "social", "librarything_intel": "social",
    "bookshop_intel": "social", "storygraph_intel": "social",
    # --- New job board arms ---
    "indeed_profile": "work", "ziprecruiter_profile": "work",
    "careerbuilder_profile": "work", "monster_profile": "work",
    "dice_profile": "work", "simplyhired_profile": "work",
    "lemon_io_profile": "work", "braintrust_profile": "work",
    "gun_io_profile": "work", "remoteok_profile": "work",
    "weworkremotely_profile": "work", "flexjobs_profile": "work",
    "powertofly_profile": "work", "authentic_jobs_profile": "work",
    "jooble_profile": "work",
    # --- New freelance platform arms ---
    "freelancer_com_profile": "work", "designcrowd_profile": "work",
    "themeforest_profile": "work", "creativemarket_profile": "work",
    "microverse_profile": "work", "workingnotworking_profile": "work",
    "codecanyon_profile": "work", "graphicriver_profile": "work",
    "envato_elements_profile": "work", "solidgigs_profile": "work",
    "truelancer_profile": "work", "hirable_profile": "work",
    # --- Sports analytics arms (sports_analytics_intel.py) ---
    "sports_analytics_intel": "personal",
    # --- Maker / DIY community arms (maker_diy_intel.py) ---
    "maker_diy_intel": "social",
    # --- Tabletop gaming arms (tabletop_gaming_intel.py) ---
    "tabletop_gaming_intel": "social",
    # --- Car / automotive arms (car_automotive_intel.py) ---
    "car_automotive_intel": "social",
    # --- journalism / news CMS arms (journalism_news_intel.py) ---
    "wordpress_author_intel": "media", "blogger_profile_intel": "media",
    "typepad_intel": "media", "tumblr_news_intel": "social",
    "squarespace_intel": "media", "weebly_intel": "media",
    "wix_intel": "media", "wordpress_org_intel": "media",
    "drupal_org_intel": "media", "joomla_ext_intel": "media",
    # --- podcast platform additions (podcast_platforms_intel.py) ---
    "listennotes_intel": "media", "podbean_intel": "media",
    "buzzsprout_intel": "media", "transistor_fm_intel": "media",
    "simplecast_intel": "media", "podomatic_intel": "media",
    # --- newsletter platform additions (newsletter_intel.py) ---
    "ghost_newsletter_intel": "media", "revue_newsletter_intel": "media",
    "beehiiv_at_intel": "media", "convertkit_creator_intel": "media",
    "mailchimp_archive_intel": "media", "constantcontact_intel": "media",
    # --- media / press arms (media_press_intel.py) ---
    "medium_pub_intel": "media", "muck_rack_intel": "media",
    "journalism_co_uk_intel": "media", "columbia_jr_intel": "media",
    "the_intercept_intel": "media", "vice_author_intel": "media",
    "buzzfeed_author_intel": "media", "vox_author_intel": "media",
    "verge_author_intel": "media", "techcrunch_author_intel": "media",
    # --- fintech / crypto-exchange arms (fintech_intel.py) ---
    "cashapp_intel": "personal", "venmo_intel": "personal",
    "paypal_intel": "personal", "revolut_intel": "personal",
    "wise_intel": "personal", "robinhood_intel": "work",
    "coinbase_intel": "work", "binance_intel": "work",
    "kraken_intel": "work", "crypto_com_intel": "work",
    "debank_intel": "work", "zapper_intel": "work",
    "zerion_intel": "work", "gitcoin_profile_intel": "work",
    "uniswap_intel": "work",
    # --- e-commerce / marketplace arms (ecommerce_intel.py) ---
    "ebay_intel": "work", "amazon_seller_intel": "work",
    "etsy_intel": "work", "depop_intel": "work",
    "poshmark_intel": "work", "mercari_intel": "work",
    "vinted_intel": "work", "grailed_intel": "work",
    "stockx_intel": "work", "gumtree_intel": "work",
    "olx_intel": "work", "flipkart_seller_intel": "work",
    "shopee_intel": "work", "lazada_intel": "work",
    "craigslist_intel": "personal",
    # --- payment / creator monetisation arms (payment_intel.py) ---
    "patreon_intel": "personal", "buymeacoffee_intel": "personal",
    "kofi_intel": "personal", "gofundme_intel": "personal",
    "streamlabs_intel": "personal", "throne_intel": "personal",
    "boosty_intel": "personal", "subscribestar_intel": "personal",
    "fanbox_intel": "personal", "benevity_intel": "personal",
    # --- Home / interior design arms (home_design_intel.py) ---
    "houzz_intel": "personal", "apartment_therapy_intel": "social",
    "room_intel": "social", "home_design_intel_base": "personal",
    "pinterest_home_intel": "social", "roomsketcher_intel": "personal",
    "homeaway_intel": "personal", "airbnb_host_intel": "personal",
    "couchsurfing_deep_intel": "personal", "hipcamp_intel": "personal",
    "hipflat_intel": "personal", "fixya_intel": "social",
    "instructables_home_intel": "social", "bhg_circle_intel": "social",
    "dwell_intel": "social",
    # --- Health & wellness arms (health_wellness_intel.py) ---
    "strava_health_intel": "personal", "fitbit_intel": "personal",
    "garmin_connect_intel": "personal", "myfitnesspal_deep_intel": "personal",
    "cronometer_deep_intel": "personal", "noom_intel": "personal",
    "headspace_intel": "personal", "calm_intel": "personal",
    "peloton_intel": "personal", "zwift_intel": "personal",
    "fitocracy_intel": "personal", "dailymile_intel": "personal",
    "sparkpeople_intel": "personal",
    # --- Medical professional arms (medical_professional_intel.py) ---
    "doximity_intel": "work", "healthgrades_intel": "work",
    "vitals_intel": "work", "ratemds_intel": "work",
    "practo_intel": "work", "zocdoc_intel": "work",
    "webmd_doctor_intel": "work", "pubmed_researcher_intel": "work",
    "orcid_deep_intel": "work", "researchgate_deep_intel": "work",
    "medical_professional_intel": "work",
    # --- Mental health arms (mental_health_intel.py) ---
    "talkspace_intel": "work", "betterhelp_intel": "work",
    "psychology_today_intel": "work", "sevencups_intel": "social",
    "forums_mentalhealth_intel": "social", "mind_org_intel": "social",
    "reachout_intel": "social", "nami_community_intel": "social",
    # --- Fashion & beauty arms (fashion_beauty_intel.py) ---
    "instagram_fashion_intel": "social", "pinterest_fashion_intel": "social",
    "polyvore_intel": "social", "lookbook_intel": "social",
    "chicisimo_intel": "social", "fashiolista_intel": "social",
    "stylewe_intel": "social", "depop_fashion_intel": "social",
    "vinted_fashion_intel": "social", "poshmark_fashion_intel": "social",
    "sephora_intel": "social", "beautylish_intel": "social",
    "influenster_intel": "social", "beautytalk_intel": "social",
    "covetfashion_intel": "social",
    # --- Home & interior design arms (home_design_intel.py) ---
    "houzz_intel": "personal", "apartment_therapy_intel": "personal",
    "room_intel": "personal", "home_design_intel_base": "personal",
    "pinterest_home_intel": "personal", "roomsketcher_intel": "personal",
    "homeaway_intel": "personal", "airbnb_host_intel": "personal",
    "couchsurfing_deep_intel": "personal", "hipcamp_intel": "personal",
    "hipflat_intel": "personal", "fixya_intel": "personal",
    "instructables_home_intel": "personal", "bhg_circle_intel": "personal",
    "dwell_intel": "personal",
    # --- Arts & crafts arms (arts_crafts_intel.py) ---
    "ravelry_intel": "social", "craftsy_intel": "social",
    "etsy_maker_intel": "social", "spoonflower_intel": "social",
    "zazzle_intel": "social", "redbubble_maker_intel": "social",
    "society6_intel": "social", "deviantart_maker_intel": "social",
    "artsy_intel": "social", "artstation_maker_intel": "social",
    "behance_deep_maker_intel": "social", "dribbble_maker_intel": "social",
    "creativefabrica_intel": "social", "cricut_intel": "social",
    "silhouette_intel": "social",
    # --- twitter_x_deep_intel.py: 15 arms ---
    "twitter_username_check": "social",
    "twitter_id_lookup": "social",
    "x_profile_deep": "social",
    "nitter_intel": "social",
    "twstalker_intel": "social",
    "tweetbeaver_intel": "social",
    "twitonomy_intel": "social",
    "socialblade_twitter": "social",
    "botometer_intel": "social",
    "tweepdiff_intel": "social",
    "truthsocial_intel": "social",
    "parler_intel": "social",
    "mastodon_intel": "social",
    "gab_intel": "social",
    "mewe_intel": "social",
    # --- instagram_tiktok_deep.py: 15 arms ---
    "instagram_web_intel": "social",
    "instagram_stories_intel": "social",
    "tiktok_web_intel": "social",
    "tiktok_bio_intel": "social",
    "snapchat_public_intel": "social",
    "vsco_intel": "social",
    "BeReal_intel": "social",
    "instagram_reel_intel": "social",
    "threads_intel": "social",
    "likee_intel": "social",
    "triller_intel": "social",
    "byte_intel": "social",
    "clubhouse_intel": "social",
    "twitter_spaces_intel": "social",
    "audiospace_intel": "social",
    # --- reddit_community_intel.py: 15 arms ---
    "reddit_user_deep": "social",
    "reddit_subreddit_intel": "social",
    "reddit_post_history": "social",
    "lemmy_instance_intel": "social",
    "kbin_intel": "social",
    "beehaw_intel": "social",
    "voat_intel": "social",
    "saidit_intel": "social",
    "ruqqus_intel": "social",
    "aether_intel": "social",
    "tildes_deep_intel": "social",
    "lobsters_deep_intel": "social",
    "hackernews_user_intel": "social",
    "barnacl_es_intel": "social",
    "dev_to_deep": "social",
    # --- breach_monitor_intel.py: 15 breach detection arms ---
    "dehashed_intel": "personal",
    "leakcheck_intel": "personal",
    "spycloud_intel": "personal",
    "hashes_org_intel": "personal",
    "breachcompilation_intel": "personal",
    "intelx_intel": "personal",
    "leak_lookup_intel": "personal",
    "weleakinfo_intel": "personal",
    "snusbase_intel": "personal",
    "hashibi_intel": "personal",
    "breach_directory_intel": "personal",
    "ghostproject_intel": "personal",
    "h8mail_intel": "personal",
    "databreach_intel": "personal",
    "leakix_intel": "personal",
    # --- threat_intel.py: 15 new threat intelligence arms ---
    "alienvault_otx_intel": "personal",
    "abuseipdb_intel": "personal",
    "phishtank_intel": "personal",
    "google_safe_browsing_intel": "personal",
    "virustotal_hash_intel": "personal",
    "threatcrowd_intel": "personal",
    "censys_intel": "personal",
    "ipinfo_intel": "personal",
    "maxmind_intel": "personal",
    "ipqualityscore_intel": "personal",
    "fraud_labs_intel": "personal",
    "apivoid_intel": "personal",
    "blocklist_de_intel": "personal",
    "spamhaus_intel": "personal",
    "mxtoolbox_intel": "personal",
    # --- travel_location_intel.py ---
    "tripadvisor_profile_intel": "personal", "airbnb_host_intel": "personal",
    "booking_intel": "personal", "vrbo_intel": "personal",
    "couchsurfing_intel": "personal", "nomadlist_intel": "personal",
    "tripit_intel": "personal", "travello_intel": "personal",
    "polarsteps_intel": "personal", "komoot_intel": "personal",
    "alltrails_intel": "personal", "mapillary_intel": "personal",
    "openstreetmap_intel": "personal", "geocaching_intel": "personal",
    # --- devtools_cloud_intel.py ---
    "vercel_intel": "work", "netlify_intel": "work", "heroku_intel": "work",
    "digitalocean_intel": "work", "cloudflare_community_intel": "work",
    "aws_community_intel": "work", "postman_intel": "work",
    "jsfiddle_intel": "work", "codesandbox_intel": "work",
    "stackblitz_intel": "work", "gitpod_intel": "work",
    "railway_intel": "work", "supabase_intel": "work",
    "planetscale_intel": "work",
    # --- photography_visual_intel.py ---
    "flickr_intel": "social", "pixabay_intel": "social",
    "unsplash_deep_intel": "social", "pexels_intel": "social",
    "shutterstock_intel": "work", "fivehundredpx_intel": "social",
    "viewbug_intel": "social", "smugmug_intel": "social",
    "behance_deep_intel": "work", "dribbble_deep_intel": "work",
    "artstation_deep_intel": "work", "deviantart_deep_intel": "social",
    "canva_intel": "work", "figma_intel": "work",
        # --- archive_web_intel.py: 15 web archive & corporate registry arms ---
    "wayback_machine_intel": "work",
    "wayback_snapshots_intel": "work",
    "archive_today_intel": "work",
    "cachedview_intel": "work",
    "timetravel_mementos_intel": "work",
    "googlecache_intel": "work",
    "archive_org_account_intel": "work",
    "opencorporates_intel": "work",
    "northdata_intel": "work",
    "corpwatch_intel": "work",
    "bbb_intel": "work",
    "yelp_biz_intel": "work",
    "google_my_business_intel": "work",
    "foursquare_venue_intel": "work",
    "tripadvisor_biz_intel": "work",
    # --- legal_compliance_intel.py: legal/regulatory/IP arms ---
    "sec_edgar_intel": "work", "fcc_license_intel": "work",
    "patents_google_intel": "work", "justia_intel": "work",
    "courtlistener_intel": "work", "patents_epo_intel": "work",
    "trademark_intel": "work",
    # --- opsec_exposure_intel.py: 15 OPSEC / digital exposure arms ---
    "google_footprint_intel": "personal",
    "bing_footprint_intel": "personal",
    "duckduckgo_footprint_intel": "personal",
    "web_mentions_intel": "personal",
    "pastebin_search_intel": "personal",
    "scribd_intel": "personal",
    "slideshare_deep_intel": "personal",
    "google_docs_intel": "personal",
    "dropbox_intel": "personal",
    "box_intel": "personal",
    "onedrive_intel": "personal",
    "gist_search_intel": "work",
    "codepen_intel": "work",
    "jsfiddle_intel": "work",
    "repl_it_intel": "work",
    # --- google_workspace_intel.py: 15 Google ecosystem arms ---
    "google_plus_intel": "social",
    "google_scholar_intel": "work",
    "youtube_channel_intel": "social",
    "google_maps_intel": "personal",
    "google_play_deep": "work",
    "gmail_check_intel": "personal",
    "google_calendar_intel": "personal",
    "google_sites_intel": "personal",
    "blogger_intel": "social",
    "google_groups_intel": "social",
    "picasa_intel": "social",
    "google_classroom_intel": "work",
    "google_meet_intel": "work",
    "google_drive_intel": "personal",
    "google_myactivity_intel": "personal",
    # --- music_streaming_intel.py: 15 new music platform arms ---
    "spotify_artist_intel": "social",
    "apple_music_intel": "social",
    "soundcloud_deep_intel": "social",
    "bandcamp_deep_intel": "social",
    "audiomack_deep_intel": "social",
    "reverbnation_deep_intel": "social",
    "genius_artist_intel": "social",
    "setlistfm_deep_intel": "social",
    "discogs_deep_intel": "social",
    "rateyourmusic_intel": "social",
    "last_fm_deep_intel": "social",
    "soundclick_intel": "social", "genius_intel": "social",
    "musixmatch_intel": "social", "setlist_fm_intel": "social",
    "discogs_intel": "social", "soundtrap_intel": "social",
    "splice_intel": "social", "looperman_intel": "social",
    "gigsalad_music_intel": "social",
    # esports_gaming_deep_intel.py: 14 arms
    "vlr_gg_intel": "social",
    "aoe_nexus_intel": "social",
    "leagueofgraphs_intel": "social",
    "dotabuff_intel": "social",
    "stratz_intel": "social",
    "aligulac_intel": "social",
    "trackmania_exchange_intel": "social",
    "rocket_league_intel": "social",
    "apex_tracker_intel": "social",
    "overwatch_intel": "social",
    "warzone_intel": "social",
    "escape_from_tarkov_intel": "social",
    "minecraft_intel": "social",
    "roblox_intel": "social",
    # photography_art_intel.py: 14 arms
    "vsco_deep_intel": "social",
    "unsplash_deep_intel": "social",
    "pexels_intel": "social",
    "pixabay_intel": "social",
    "artstation_deep_intel": "social",
    "behance_deep_intel": "social",
    "society6_intel": "social",
    "redbubble_intel": "social",
    "teepublic_intel": "social",
    "threadless_intel": "social",
    "shutterstock_deep_intel": "social",
    "adobe_stock_intel": "social",
    "canva_intel": "social",
    "envato_intel": "social",
    # fintech_analyst_intel.py: 13 arms
    "seeking_alpha_intel": "work",
    "motley_fool_intel": "work",
    "investopedia_intel": "work",
    "tradingview_deep_intel": "work",
    "stocktwits_intel": "work",
    "marketwatch_intel": "work",
    "coingecko_deep_intel": "work",
    "coinmarketcap_intel": "work",
    "messari_intel": "work",
    "morning_star_intel": "work",
    "bloomberg_intel": "work",
    "forbes_intel": "work",
    "yahoo_finance_intel": "work",
    # tech_media_intel.py: 13 arms
    "techcrunch_intel": "work",
    "the_verge_intel": "work",
    "wired_intel": "work",
    "ars_technica_intel": "work",
    "engadget_intel": "work",
    "gizmodo_intel": "work",
    "mit_tech_review_intel": "work",
    "zdnet_intel": "work",
    "computerworld_intel": "work",
    "infoworld_intel": "work",
    "ieee_spectrum_intel": "work",
    "science_daily_intel": "work",
    "new_scientist_intel": "work",
    "musicbrainz_intel": "social",
    "allmusic_intel": "social",
    "jamendo_deep_intel": "social",
    "mixcloud_deep_intel": "social",
    # --- education_mooc_intel.py: 15 education/MOOC arms ---
    "coursera_deep_intel": "work",
    "edx_intel": "work",
    "udemy_intel": "work",
    "khan_academy_intel": "work",
    "codecademy_deep_intel": "work",
    "pluralsight_intel": "work",
    "linkedin_learning_intel": "work",
    "skillshare_intel": "work",
    "teachable_deep_intel": "work",
    "udacity_intel": "work",
    "brilliant_intel": "work",
    "datacamp_intel": "work",
    "leetcode_deep_intel": "work",
    "hackerrank_deep_intel": "work",
    "codeforces_deep_intel": "work",
    # --- influencer_analytics_intel.py: 15 influencer analytics arms ---
    "socialblade_intel": "social",
    "socialblade_twitter_intel": "social",
    "socialblade_instagram_intel": "social",
    "socialblade_tiktok_intel": "social",
    "hypeauditor_intel": "social",
    "not_just_analytics_intel": "social",
    "influencermarketinghub_intel": "social",
    "klear_intel": "social",
    "traackr_intel": "social",
    "modash_intel": "social",
    "phlanx_intel": "social",
    "followerwonk_intel": "social",
    "tweetreach_intel": "social",
    "mention_intel": "social",
    "brand24_intel": "social",
    # --- content_creator_intel.py: 13 new content creator arms (creator_economy_intel + gumroad_intel already registered) ---
    "stan_store_intel": "social",
    "fourthwall_intel": "social",
    "whop_intel": "social",
    "circle_so_intel": "social",
    "kajabi_intel": "social",
    "teachable_intel": "social",
    "thinkific_intel": "social",
    "podia_intel": "social",
    "mighty_networks_intel": "social",
    "discourse_intel": "social",
    "substack_deep_intel": "social",
    "ghost_deep_intel": "social",
    "beehiiv_deep_intel": "social",
    # --- sports_esports_intel.py: 15 sports and esports arms ---
    "mlb_intel": "social",
    "nfl_intel": "social",
    "nba_intel": "social",
    "espn_intel": "social",
    "sofascore_intel": "social",
    "whoscored_intel": "social",
    "transfermarkt_intel": "social",
    "sportsreference_intel": "social",
    "liquipedia_intel": "social",
    "vlr_gg_intel": "social",
    "hltv_intel": "social",
    "aoeelo_intel": "social",
    "chess_speed_intel": "social",
    "esportsearnings_intel": "social",
    "gamersrdy_intel": "social",
    # --- indian_platforms_intel.py: 15 India-specific platform arms ---
    "moj_intel": "social",
    "josh_intel": "social",
    "sharechat_intel": "social",
    "koo_intel": "social",
    "naukri_intel": "social",
    "shine_intel": "social",
    "acres_99_intel": "social",
    "magicbricks_intel": "social",
    "flipkart_profile_intel": "social",
    "meesho_intel": "social",
    "snapdeal_intel": "social",
    "zomato_profile_intel": "social",
    "swiggy_intel": "social",
    "paytm_intel": "social",
    "phonepe_intel": "social",
    # --- chinese_platforms_intel.py: 15 Chinese/Asian platform arms ---
    "weibo_deep_intel": "social",
    "wechat_intel": "social",
    "bilibili_intel": "social",
    "douyin_intel": "social",
    "zhihu_intel": "social",
    "tiktok_global_intel": "social",
    "xhs_intel": "social",
    "kuaishou_intel": "social",
    "line_deep_intel": "social",
    "kakao_intel": "social",
    "naver_blog_intel": "social",
    "naver_cafe_intel": "social",
    "cyworld_intel": "social",
    "twitter_jp_intel": "social",
    "mixi_intel": "social",
    # --- russian_platforms_intel.py: 15 Russian/Eastern European platform arms ---
    "vk_deep_intel": "social",
    "ok_ru_deep_intel": "social",
    "telegram_public_intel": "social",
    "yandex_map_intel": "social",
    "habr_intel": "social",
    "pikabu_intel": "social",
    "livejournal_intel": "social",
    "myspace_russia_intel": "social",
    "mail_ru_intel": "social",
    "zveronline_intel": "social",
    "avito_intel": "social",
    "cian_intel": "social",
    "hh_ru_intel": "social",
    "superjob_intel": "social",
    "linkedin_russia_intel": "social",
    # --- academic_research_intel.py: 12 new academic/research arms ---
    "google_scholar_deep_intel": "work",
    "semantic_scholar_deep_intel": "work",
    "ssrn_intel": "work",
    "pubmed_intel": "work",
    "arxiv_intel": "work",
    "orcid_deep_intel": "work",
    "figshare_intel": "work",
    "zenodo_intel": "work",
    "loop_frontiers_intel": "work",
    "publons_intel": "work",
    "impactstory_intel": "work",
    "dimensions_intel": "work",
    # --- podcast_audio_intel.py: 15 individual podcast platform arms ---
    "spotify_podcast_intel": "social",
    "apple_podcasts_intel": "social",
    "google_podcasts_intel": "social",
    "anchor_fm_intel": "social",
    "podchaser_intel": "social",
    "podbean_intel": "social",
    "simplecast_intel": "social",
    "buzzsprout_intel": "social",
    "transistorfm_intel": "social",
    "castos_intel": "social",
    "redcircle_intel": "social",
    "player_fm_intel": "social",
    "listen_notes_intel": "social",
    "castbox_intel": "social",
    "overcast_intel": "social",
    # --- volunteering_charity_intel.py: 15 volunteering/charity arms ---
    "justgiving_intel": "personal",
    "crowdfunder_intel": "personal",
    "gofundme_intel": "personal",
    "kickstarter_deep_intel": "personal",
    "indiegogo_intel": "personal",
    "opencollective_intel": "personal",
    "donorbox_intel": "personal",
    "fundrize_intel": "personal",
    "charity_navigator_intel": "personal",
    "give_org_intel": "personal",
    "globalgiving_deep_intel": "personal",
    "benevity_intel": "personal",
    "volunteer_world_intel": "personal",
    "workaway_intel": "personal",
    "worldpackers_intel": "personal",
    # --- github_deep_intel.py: 15 GitHub/GitLab/Bitbucket/Codeberg deep arms ---
    "github_contributions_graph": "work",
    "github_orgs_intel": "work",
    "github_starred_intel": "work",
    "github_gists_intel": "work",
    "gitlab_deep_intel": "work",
    "bitbucket_intel": "work",
    "sourcehut_intel": "work",
    "codeberg_intel": "work",
    "gitea_intel": "work",
    "forgejo_intel": "work",
    "launchpad_intel": "work",
    "phabricator_intel": "work",
    "gitkraken_intel": "work",
    "azure_devops_intel": "work",
    "jetbrains_space_intel": "work",
    # --- stackoverflow_deep2_intel.py: 15 Stack Exchange network arms ---
    "stackoverflow_deep2_intel": "work",
    "stackexchange_meta_intel": "work",
    "superuser_intel": "work",
    "serverfault_deep_intel": "work",
    "askubuntu_intel": "work",
    "security_stackexchange_intel": "work",
    "mathoverflow_intel": "work",
    "devops_stackexchange_intel": "work",
    "apple_stackexchange_intel": "work",
    "android_stackexchange_intel": "work",
    "gaming_stackexchange_intel": "work",
    "travel_stackexchange_intel": "work",
    "cooking_stackexchange_intel": "work",
    "movies_stackexchange_intel": "work",
    "networkengineering_stackexchange_intel": "work",
    # --- ansible_devops_intel.py: 15 DevOps/package registry arms ---
    "ansible_galaxy_intel": "work",
    "terraform_registry_intel": "work",
    "docker_hub_deep_intel": "work",
    "pypi_deep_intel": "work",
    "rubygems_deep_intel": "work",
    "nuget_deep_intel": "work",
    "cargo_deep_intel": "work",
    "pub_dev_intel": "work",
    "maven_deep_intel": "work",
    "gradle_intel": "work",
    "hackage_intel": "work",
    "cran_intel": "work",
    "conda_forge_intel": "work",
    "homebrew_intel": "work",
    "openwrt_intel": "work",
    # --- crypto_blockchain_intel.py: 15 arms ---
    "etherscan_intel": "personal",
    "bscscan_intel": "personal",
    "polygonscan_intel": "personal",
    "debank_intel": "personal",
    "zerion_intel": "personal",
    "opensea_intel": "personal",
    "nftgo_intel": "personal",
    "magic_eden_intel": "personal",
    "solana_explorer_intel": "personal",
    "bitcoin_explorer_intel": "personal",
    "coinbase_profile_intel": "personal",
    "binance_profile_intel": "personal",
    "crypto_com_intel": "personal",
    "kraken_intel": "personal",
    "coingecko_portfolio_intel": "personal",
    # --- stock_trading_intel.py: 15 arms ---
    "robinhood_intel": "personal",
    "etoro_intel": "personal",
    "tradingview_intel": "personal",
    "stocktwits_intel": "personal",
    "seeking_alpha_intel": "personal",
    "motley_fool_intel": "personal",
    "zacks_intel": "personal",
    "finviz_intel": "personal",
    "m1_finance_intel": "personal",
    "wealthsimple_intel": "personal",
    "betterment_intel": "personal",
    "fundrise_intel": "personal",
    "angel_investing_intel": "personal",
    "carta_intel": "work",
    "sharesies_intel": "personal",
    # --- job_career_intel.py: 15 arms ---
    "linkedin_deep_intel": "work",
    "glassdoor_intel_new": "work",
    "indeed_intel": "work",
    "monster_intel": "work",
    "ziprecruiter_intel": "work",
    "wellfound_intel": "work",
    "hired_intel": "work",
    "toptal_intel": "work",
    "upwork_intel": "work",
    "fiverr_deep_intel": "work",
    "freelancer_intel": "work",
    "guru_intel": "work",
    "people_per_hour_intel": "work",
    "workmarket_intel": "work",
    "designs_99_intel": "work",
    # --- writing_publishing_intel.py: 15 writing/publishing platform arms ---
    "medium_deep_intel": "social",
    "substack_deep_intel": "social",
    "ghost_intel": "social",
    "wordpress_deep_intel": "social",
    "typepad_intel": "social",
    "blogger_deep_intel": "social",
    "write_as_intel": "social",
    "dev_to_deep_intel": "social",
    "hashnode_intel": "social",
    "beehiiv_intel": "social",
    "mirror_xyz_intel": "social",
    "paragraph_xyz_intel": "social",
    "readable_intel": "social",
    "vocal_media_intel": "social",
    "buttondown_intel": "social",
    # --- community_forum_intel.py: 15 community/forum platform arms ---
    "discourse_intel": "social",
    "flarum_intel": "social",
    "vanilla_forums_intel": "social",
    "phpbb_intel": "social",
    "xenforo_intel": "social",
    "invision_intel": "social",
    "lemmy_deep_intel": "social",
    "beehaw_deep_intel": "social",
    "kbin_deep_intel": "social",
    "lobsters_deep_intel": "social",
    "tildes_deep_intel": "social",
    "saidit_deep_intel": "social",
    "voat_deep_intel": "social",
    "mefi_intel": "social",
    "slashdot_intel": "social",
    # --- sports_news_intel.py: 15 sports/streaming platform arms ---
    "twitch_deep_intel": "social",
    "youtube_gaming_intel": "social",
    "dlive_intel": "social",
    "trovo_intel": "social",
    "kick_intel": "social",
    "rumble_intel": "social",
    "odysee_intel": "social",
    "bitchute_intel": "social",
    "nicovideo_intel": "social",
    "afreecatv_intel": "social",
    "nimo_intel": "social",
    "booyah_intel": "social",
    "medal_intel": "social",
    "outplayed_intel": "social",
    "streamable_intel": "social",
    # --- food_beverage_intel.py: 15 arms ---
    "yelp_profile_intel": "personal",
    "zomato_intel": "personal",
    "opentable_intel": "personal",
    "food52_intel": "personal",
    "seriouseats_intel": "personal",
    "epicurious_intel": "personal",
    "cookpad_intel": "personal",
    "tasting_table_intel": "personal",
    "beeradvocate_intel": "personal",
    "ratebeer_intel": "personal",
    "delish_intel": "personal",
    "kitchn_intel": "personal",
    # --- pet_animal_intel.py: 15 pet/animal/veterinary arms ---
    "petfinder_intel": "social",
    "dogster_intel": "social",
    "catster_intel": "social",
    "purina_intel": "social",
    "vetstreet_intel": "social",
    "petmd_intel": "social",
    "iheartcats_intel": "social",
    "iheartdogs_intel": "social",
    "barkpost_intel": "social",
    "rover_intel": "social",
    "wag_intel": "social",
    "birdwatchingdaily_intel": "social",
    "xeno_canto_intel": "social",
    "ebird_intel": "social",
    "inaturalist_deep_intel": "social",
    # --- fitness_sport_tracking_intel.py: 15 arms ---
    "mapmyfitness_intel": "personal",
    "nike_run_club_intel": "personal",
    "adidas_running_intel": "personal",
    "garmin_connect_deep_intel": "personal",
    "polar_flow_intel": "personal",
    "wahoo_intel": "personal",
    "sports_tracker_intel": "personal",
    "endomondo_intel": "personal",
    "fitbit_deep_intel": "personal",
    "whoop_intel": "personal",
    "oura_ring_intel": "personal",
    "eight_sleep_intel": "personal",
    # --- streaming_video_intel.py: 15 video streaming arms ---
    "youtube_channel_deep_intel": "social",
    "twitch_streamer_intel": "social",
    "dailymotion_intel": "social",
    "vimeo_deep_intel": "social",
    "peertube_intel": "social",
    "lbry_intel": "social",
    "brightcove_intel": "social",
    "wistia_intel": "social",
    "uscreen_intel": "social",
    "vzaar_intel": "social",
    "jwplayer_intel": "social",
    "kaltura_intel": "social",
    "sproutvideo_intel": "social",
    "vidyard_intel": "social",
    "vzaar_deep_intel": "social",
    # --- music_artist_intel.py: 15 music artist arms ---
    "spotify_artist_deep_intel": "social",
    "apple_music_artist_intel": "social",
    "youtube_music_intel": "social",
    "soundcloud_deep_intel": "social",
    "tidal_intel": "social",
    "amazon_music_intel": "social",
    "pandora_intel": "social",
    "napster_intel": "social",
    "deezer_intel": "social",
    "audiomack_deep_intel": "social",
    "beatport_intel": "social",
    "traxsource_intel": "social",
    "resident_advisor_intel": "social",
    "mixcloud_deep_intel": "social",
    "bandlab_intel": "social",
    # --- wearables_iot_intel.py: 15 wearables/IoT arms ---
    "smartthings_intel": "personal",
    "home_assistant_intel": "personal",
    "hackaday_io_intel": "personal",
    "wyzecam_intel": "personal",
    "arlo_intel": "personal",
    "ring_intel": "personal",
    "nest_intel": "personal",
    "hubitat_intel": "personal",
    "openhab_intel": "personal",
    "apple_homekit_intel": "personal",
    "samsung_connect_intel": "personal",
    "philips_hue_intel": "personal",
    "vera_intel": "personal",
    "wink_intel": "personal",
    "particle_intel": "personal",
    "domain_intel": "personal", "news_mention_intel": "personal",
    # devops_infrastructure_intel.py: 14 arms
    "docker_hub_intel": "work", "hashicorp_intel": "work",
    "kubernetes_intel": "work", "grafana_intel": "work",
    "jenkins_intel": "work", "elastic_intel": "work",
    "atlassian_intel": "work", "jfrog_intel": "work",
    "cloudflare_community_deep_intel": "work", "mongo_intel": "work",
    "redis_intel": "work", "cypress_intel": "work",
    "sentry_intel": "work", "postman_community_intel": "work",
    # digital nomad / remote work / freelancing
    "nomadlist_intel": "personal", "remote_ok_intel": "work",
    "toptal_deep_intel": "work", "malt_intel": "work",
    "contra_intel": "work", "99designs_intel": "work",
    "codementor_intel": "work", "reedsy_intel": "work",
    "twine_intel": "work", "bark_intel": "work",
    "taskrabbit_intel": "work", "gigsalad_intel": "work",
    "alignable_intel": "work", "proofhub_intel": "work",
    "superpeer_intel": "work",
    # lifestyle / fashion / beauty / style
    "pinterest_deep_intel": "social", "tumblr_deep_intel": "social",
    "lookbook_deep_intel": "social", "polyvore_intel": "social",
    "depop_deep_intel": "social", "poshmark_deep_intel": "social",
    "vinted_deep_intel": "social", "sephora_intel": "social",
    "ulta_intel": "social", "beautylish_intel": "social",
    "stylewe_intel": "social", "fashionbeans_intel": "social",
    "coveteur_intel": "social", "hypebeast_intel": "social",
    "stockx_intel": "social",
    # gaming hardware / console / peripheral community
    "razer_intel": "social", "logitech_intel": "social",
    "corsair_intel": "social", "asus_rog_intel": "social",
    "nvidia_intel": "work", "amd_intel": "work",
    "steelseries_intel": "social", "pcmasterrace_intel": "social",
    "twitch_intel": "social", "discord_lookup_intel": "social",
    "xbox_live_intel": "social", "psn_intel": "social",
    "nintendo_intel": "social", "gog_intel": "social",
    # security research / bug bounty / CTF
    "hackerone_intel": "social", "bugcrowd_intel": "social",
    "intigriti_intel": "social", "ctftime_intel": "social",
    "vulnhub_intel": "social", "exploit_db_intel": "social",
    "shodan_intel": "personal", "virustotal_intel": "personal",
    "snyk_intel": "work", "securitytrails_intel": "work",
    "pwnedlabs_intel": "social", "tryhackme_intel": "social",
    "hackthebox_intel": "social", "root_me_intel": "social",
    "pwn_college_intel": "social",
    # sports celebrity
    "espn_athlete_intel": "social", "sofascore_intel": "social",
    "transfermarkt_intel": "social", "sports_reference_intel": "social",
    "nba_intel": "social", "fifa_intel": "social",
    "chess_com_deep_intel": "social", "lichess_deep_intel": "social",
    "faceit_deep_intel": "social", "op_gg_deep_intel": "social",
    "trackmania_intel": "social",
    # government_public_intel.py: 15 government/public records arms
    "govinfo_intel": "personal",
    "opensecrets_intel": "personal",
    "fec_intel": "personal",
    "congress_intel": "personal",
    "whitehouse_intel": "personal",
    "govtrack_intel": "personal",
    "ballot_pedia_intel": "personal",
    "open_data_intel": "personal",
    "uk_parliament_intel": "personal",
    "eu_parliament_intel": "personal",
    "world_bank_intel": "personal",
    "transparency_intel": "personal",
    "open_corporates_deep_intel": "personal",
    "sanction_list_intel": "personal",
    "integrity_watch_intel": "personal",
    # --- genealogy_ancestry_intel.py: 15 genealogy/ancestry arms ---
    "ancestry_intel": "personal", "findagrave_intel": "personal",
    "familysearch_intel": "personal", "geni_intel": "personal",
    "wikitree_intel": "personal", "myheritage_intel": "personal",
    "werelate_intel": "personal", "fold3_intel": "personal",
    "newspapers_com_intel": "personal", "archives_gov_intel": "personal",
    "chronicling_america_intel": "personal", "gramps_intel": "personal",
    "irishgenealogy_intel": "personal", "geneanet_intel": "personal",
    "rootsweb_intel": "personal",
    # --- dating_niche_intel.py: 15 dating/social/niche platform arms ---
    "tinder_intel": "social", "hinge_intel": "social",
    "bumble_deep_intel": "social", "okcupid_intel": "social",
    "plenty_of_fish_intel": "social", "grindr_intel": "social",
    "scruff_intel": "social", "her_app_intel": "social",
    "badoo_intel": "social", "meetic_intel": "social",
    "match_intel": "social", "zoosk_intel": "social",
    "coffee_meets_bagel_intel": "social", "eharmony_intel": "social",
    "lovoo_intel": "social",
    # --- latin_american_intel.py: 15 LATAM/Spanish/Portuguese/global platform arms ---
    "mercadolibre_intel": "social",
    "rappi_intel": "social",
    "cornershop_intel": "social",
    "olx_intel": "social",
    "enjoei_intel": "social",
    "elo7_intel": "social",
    "ciao_intel": "social",
    "taringa_intel": "social",
    "letras_intel": "social",
    "ifunny_intel": "social",
    "amino_intel": "social",
    "wattpad_intel": "social",
    "deviantart_intel": "social",
    "twitter_latam_intel": "social",
    "linkedin_latam_intel": "social",
    # --- environment_sustainability_intel.py: 15 environment/sustainability arms ---
    "inat_intel": "personal",
    "ebirdlist_intel": "personal",
    "alltrails_deep_intel": "personal",
    "strava_deep_intel": "personal",
    "peakbagger_intel": "personal",
    "summitpost_intel": "personal",
    "mountainproject_intel": "personal",
    "cragconnect_intel": "personal",
    "wildernessconnect_intel": "personal",
    "globalforestwatch_intel": "personal",
    "carbonfootprint_intel": "personal",
    "replanet_intel": "personal",
    "climatecolab_intel": "personal",
    "greenpeace_intel": "personal",
    "treesforall_intel": "personal",
    # academic_publisher_intel.py: 15 academic publisher / research database arms
    "ssrn_intel": "work",
    "zenodo_intel": "work",
    "figshare_intel": "work",
    "dryad_intel": "work",
    "osf_io_intel": "work",
    "academia_edu_intel": "work",
    "mendeley_intel": "work",
    "zotero_intel": "work",
    "pubpeer_intel": "work",
    "researchgate_deep_intel": "work",
    "loop_frontiers_intel": "work",
    "nih_reporter_intel": "work",
    "springer_intel": "work",
    "wiley_intel": "work",
    "plos_intel": "work",
    # --- local_business_intel.py: 15 local business directory / review platform arms ---
    "yelp_deep_intel": "work",
    "google_maps_intel": "work",
    "tripadvisor_deep_intel": "work",
    "angi_intel": "work",
    "homeadvisor_intel": "work",
    "thumbtack_intel": "work",
    "houzz_deep_intel": "work",
    "hipages_intel": "work",
    "bark_deep_intel": "work",
    "checkatrade_intel": "work",
    "rated_people_intel": "work",
    "bidvine_intel": "work",
    "yellow_pages_intel": "work",
    "bbb_deep_intel": "work",
    "manta_intel": "work",
    # automotive_intel.py: 14 arms
    "edmunds_intel": "social", "cars_com_intel": "social",
    "autotrader_intel": "social", "motorsport_intel": "social",
    "f1_fantasy_intel": "social", "bimmerpost_intel": "social",
    "ford_forum_intel": "social", "miata_net_intel": "social",
    "caranddriver_intel": "social", "topgear_intel": "social",
    "jalopnik_intel": "social", "hemmings_intel": "social",
    "bring_a_trailer_intel": "social", "rennlist_intel": "social",
    # --- creator_economy_intel.py: 15 bio-link / creator economy arms ---
    "gumroad_deep_intel": "social",
    "later_intel": "social",
    "lnk_bio_intel": "social",
    "tap_bio_intel": "social",
    "milkshake_intel": "social",
    "flavors_intel": "social",
    "fold_io_intel": "social",
    "typedream_intel": "social",
    "universe_intel": "social",
    "linktree_deep_profile_intel": "social",
    "beacons_deep_intel": "social",
    "carrd_deep_intel": "social",
    "about_me_deep_intel": "social",
    "bio_link_deep_intel": "social",
    # --- spiritual_wellness_intel.py: 10 new spiritual/wellness/crowdfunding arms ---
    "insight_timer_deep_intel": "personal",
    "headspace_community_intel": "personal",
    "calm_intel_deep": "personal",
    "mindbodyonline_intel": "personal",
    "yoga_journal_intel": "personal",
    "gaia_intel": "personal",
    "eckharttv_intel": "personal",
    "chopra_intel": "personal",
    "sound_cloud_spiritual": "personal",
    "patreon_spiritual": "personal",
    # --- travel_adventure_intel.py: 15 travel/adventure/tourism platform arms ---
    "iata_intel": "social",
    "couchsurfing_intel": "social",
    "warmshowers_intel": "social",
    "travelfish_intel": "social",
    "lonely_planet_intel": "social",
    "roughguides_intel": "social",
    "matador_intel": "social",
    "travel_blog_intel": "social",
    "globalgrind_travel_intel": "social",
    "thorn_tree_intel": "social",
    "world_nomads_intel": "social",
    "kayak_intel": "social",
    "hostelworld_intel": "social",
    "booking_com_intel": "social",
    "wikivoyage_intel": "social",
    # --- blockchain_web3_intel.py: 13 new Web3/NFT/DeFi arms (etherscan/opensea already in crypto_blockchain_intel) ---
    "rarible_intel": "social",
    "foundation_intel": "social",
    "superrare_intel": "social",
    "nifty_gateway_intel": "social",
    "zora_intel": "social",
    "lens_intel": "social",
    "mirror_xyz_intel": "social",
    "paragraph_xyz_intel": "social",
    "gitcoin_intel": "social",
    "dework_intel": "social",
    "coordinape_intel": "social",
    "guild_xyz_intel": "social",
    "snapshot_intel": "social",
    # --- education_deep_intel.py: 15 education/learning/certification platform arms ---
    "udemy_intel": "work",
    "coursera_intel_deep": "work",
    "edx_intel": "work",
    "pluralsight_intel": "work",
    "skillshare_intel": "work",
    "khan_academy_intel": "work",
    "codecademy_intel": "work",
    "treehouse_intel": "work",
    "freeCodeCamp_intel": "work",
    "sololearn_intel": "work",
    "brilliant_intel": "work",
    "quizlet_intel": "work",
    "open_university_intel": "work",
    "futurelearn_intel": "work",
    "credly_intel": "work",
    # --- east_asian_intel.py: 15 Japanese/Korean/Chinese platform arms ---
    "niconico_intel": "social", "pixiv_intel": "social",
    "booth_pm_intel": "social", "fantia_intel": "social",
    "skeb_intel": "social", "marshmallow_qa_intel": "social",
    "naver_intel": "social", "kakao_story_intel": "social",
    "weibo_cn_intel": "social", "zhihu_cn_intel": "social",
    "bilibili_space_intel": "social", "douyin_user_intel": "social",
    "vtuber_wiki_intel": "social", "twitter_ja_intel": "social",
    "line_at_intel": "social",
    # --- professional_niche_intel.py: 15 niche professional networking arms ---
    "xing_intel": "work",
    "viadeo_intel": "work",
    "alignable_deep_intel": "work",
    "bark_deep_intel": "work",
    "experts_exchange_intel": "work",
    "codeproject_intel": "work",
    "dzone_intel": "work",
    "infoq_intel": "work",
    "techrepublic_intel": "work",
    "smashing_magazine_intel": "work",
    "css_tricks_intel": "work",
    "uxdesign_intel": "work",
    "product_hunt_deep_intel": "work",
    "indie_hackers_intel": "work",
    "betalist_intel": "work",
    # --- legal_professional_intel.py: 15 legal/court/professional licensing arms ---
    "avvo_intel": "work",
    "martindale_intel": "work",
    "findlaw_intel": "work",
    "justia_intel": "work",
    "law_com_intel": "work",
    "above_law_intel": "work",
    "lexology_intel": "work",
    "courtlistener_intel": "work",
    "recap_intel": "work",
    "casetext_intel": "work",
    "patent_full_intel": "work",
    "trademark_intel": "work",
    "open_secrets_pac_intel": "work",
    "npi_intel": "work",
    "license_intel": "work",
    # --- podcast_media_intel.py: 15 podcast/video/audio media arms ---
    "spreaker_intel": "social",
    "captivate_intel": "social",
    "libsyn_intel": "social",
    "podcast_index_intel": "social",
    # --- book_author_intel.py: 13 book/author/fiction platform arms ---
    "leafmarks_intel": "social",
    "wattpad_deep_intel": "social",
    "archiveofourown_intel": "social",
    "inkitt_intel": "social",
    "tapas_intel": "social",
    "webtoons_intel": "social",
    "amazon_author_intel": "social",
    "smashwords_intel": "social",
    "draft2digital_intel": "social",
    # --- nonprofit_activism_intel.py: 15 nonprofit/activism/charity arms ---
    "idealist_intel": "personal",
    "volunteermatch_intel": "personal",
    "globalgiving_intel": "personal",
    "crowdrise_intel": "personal",
    "justgiving_intel": "personal",
    "virgin_money_giving_intel": "personal",
    "razoo_intel": "personal",
    "rally_intel": "personal",
    "causes_intel": "personal",
    "actblue_intel": "personal",
    "fundly_intel": "personal",
    "mightycause_intel": "personal",
    "charity_navigator_intel": "personal",
    "guidestar_intel": "personal",
    "causeiq_intel": "personal",
    # real_estate_intel.py: 13 arms
    "zillow_intel": "work",
    "trulia_intel": "work",
    "realtor_com_intel": "work",
    "redfin_intel": "work",
    "apartments_intel": "work",
    "loopnet_intel": "work",
    "costar_intel": "work",
    "biggerpockets_intel": "work",
    "curbed_intel": "work",
    "point2homes_intel": "work",
    "rightmove_intel": "work",
    "zoopla_intel": "work",
    "domain_com_au_intel": "work",
    # medical_health_intel.py: 13 arms
    "healthgrades_intel": "work",
    "zocdoc_intel": "work",
    "doximity_intel": "work",
    "ratemds_intel": "work",
    "vitals_intel": "work",
    "webmd_intel": "work",
    "patients_like_me_intel": "work",
    "iherb_intel": "work",
    "examine_intel": "work",
    "practo_intel": "work",
    "medscape_intel": "work",
    "allnurses_intel": "work",
    "pharmacy_intel": "work",
    # --- indian_subcontinent_intel.py: 15 Indian/South Asian platform arms ---
    "sharechat_intel": "social",
    "moj_intel": "social",
    "chingari_intel": "social",
    "roposo_intel": "social",
    "koo_intel": "social",
    "naukri_intel": "social",
    "shine_intel": "social",
    "internshala_intel": "social",
    "iimjobs_intel": "social",
    "glassdoor_india_intel": "social",
    "indiamart_intel": "social",
    "quora_india_intel": "social",
    "scroll_in_intel": "social",
    "the_wire_intel": "social",
    "ndtv_intel": "social",
    # african_middleeast_intel
    "telegram_channel_intel": "social", "wechat_intel": "social",
    "vk_deep_intel": "social", "ok_ru_intel": "social",
    "nairaland_intel": "social", "jiji_intel": "social",
    "jumia_intel": "social", "konga_intel": "social",
    "olx_nigeria_intel": "social", "bayt_intel": "social",
    "naukrigulf_intel": "social", "wuzzuf_intel": "social",
    "waseet_intel": "social", "dubizzle_intel": "social",
    "souq_intel": "social",
    # sports_analytics_intel.py: 13 arms
    "fivethirtyeight_intel": "social",
    "the_athletic_intel": "social",
    "bleacher_report_intel": "social",
    "sports_reference_intel": "social",
    "basketball_ref_intel": "social",
    "pro_football_ref_intel": "social",
    "baseball_ref_intel": "social",
    "hockey_ref_intel": "social",
    "fbref_intel": "social",
    "understat_intel": "social",
    "sofascore_intel": "social",
    "whoscored_intel": "social",
    "transfermarkt_intel": "social",
    # --- russian_easteurope_intel.py: 15 Russian/Eastern European platform arms ---
    "vk_intel": "social", "ok_ru_deep_intel": "social",
    "mail_ru_intel": "social", "yandex_zen_intel": "social",
    "habr_intel": "social", "pikabu_intel": "social",
    "dtf_intel": "social", "vc_ru_intel": "social",
    "spark_ru_intel": "social", "freelancehunt_intel": "social",
    "work_ua_intel": "social", "dou_ua_intel": "social",
    "djinni_intel": "social", "robota_ua_intel": "social",
    "telegram_intel": "social",
    # --- southeast_asian_intel.py: 15 Southeast Asian platform arms ---
    "tokopedia_intel": "social", "bukalapak_intel": "social",
    "shopee_intel": "social", "lazada_intel": "social",
    "carousell_intel": "social", "kaskus_intel": "social",
    "loket_intel": "social", "grab_intel": "social",
    "foodpanda_intel": "social", "mudah_intel": "social",
    "iproperty_intel": "social", "pantip_intel": "social",
    "wongnai_intel": "social", "tiki_vn_intel": "social",
    "sendo_intel": "social",
    # --- film_entertainment_intel.py: 15 film/TV/anime/entertainment arms ---
    "imdb_intel": "social",
    "letterboxd_intel": "social",
    "icheckmovies_intel": "social",
    "filmaffinity_intel": "social",
    "trakt_tv_intel": "social",
    "simkl_intel": "social",
    "animeplanet_intel": "social",
    "myanimelist_intel": "social",
    "anilist_intel": "social",
    "anidb_intel": "social",
    "kitsu_intel": "social",
    "criticker_intel": "social",
    "metacritic_intel": "social",
    "rotten_tomatoes_intel": "social",
    "fandango_intel": "social",
    # alt_social_intel.py new arms
    "signal_intel": "social",
    "matrix_org_intel": "social",
    "element_io_intel": "social",
    "wire_intel": "social",
    "threema_intel": "social",
    "minds_intel": "social",
    "gettr_intel": "social",
    "truth_social_intel": "social",
    "rumble_profile_intel": "social",
    "clouthub_intel": "social",
    "spreely_intel": "social",
    "franksocial_intel": "social",
    # --- crypto_social_intel.py: 15 crypto/DeFi/Web3 arms ---
    "bitfinex_intel": "work", "kucoin_intel": "work",
    "crypto_twitter_intel": "work", "nansen_intel": "work",
    "dune_intel": "work", "flipside_intel": "work",
    "huobi_intel": "work", "bybit_intel": "work",
    "okx_intel": "work",
    # fashion_beauty_intel.py: 15 arms
    "lookbook_intel": "social",
    "chicisimo_intel": "social",
    "fashionista_intel": "social",
    "vogue_intel": "social",
    "harpers_bazaar_intel": "social",
    "elle_intel": "social",
    "refinery29_intel": "social",
    "net_a_porter_intel": "social",
    "hypebeast_intel": "social",
    "hypebae_intel": "social",
    "highsnobiety_intel": "social",
    "complex_intel": "social",
    "depop_intel": "social",
    "poshmark_intel": "social",
    "thredup_intel": "social",
    # motorsport_sim_intel.py: 15 motorsport/sim racing arms
    "iracingsim_intel": "social", "rf2_intel": "social", "assetto_corsa_intel": "social",
    "motorsport_games_intel": "social", "dirt_rally_intel": "social",
    "gran_turismo_intel": "social", "forza_intel": "social",
    "nascar_intel": "social", "indycar_intel": "social", "f1_forum_intel": "social",
    "autosport_intel": "social", "speedhive_intel": "social",
    "pitskill_intel": "social", "simresults_intel": "social", "traxion_intel": "social",
    # --- productivity_tools_intel.py: 15 productivity/SaaS platform arms ---
    "notion_intel": "work", "airtable_intel": "work",
    "monday_intel": "work", "asana_intel": "work",
    "basecamp_intel": "work", "trello_intel": "work",
    "zapier_intel": "work", "hubspot_intel": "work",
    "salesforce_intel": "work", "zendesk_intel": "work",
    "freshdesk_intel": "work", "intercom_intel": "work",
    "clickup_intel": "work", "typeform_intel": "work",
    "pipedrive_intel": "work",
    # --- tabletop_rpg_intel.py: 15 tabletop RPG/board game/miniature wargaming arms ---
    "bgg_intel": "social",
    "rpggeek_intel": "social",
    "dnd_beyond_intel": "social",
    "roll20_intel": "social",
    "foundry_intel": "social",
    "fantasy_grounds_intel": "social",
    "dmsguild_intel": "social",
    "drivethrurpg_intel": "social",
    "warhammerworld_intel": "social",
    "bolter_intel": "social",
    "dakkadakka_intel": "social",
    "tga_intel": "social",
    "reddit_rpg_intel": "social",
    "critical_role_intel": "social",
    "nerdist_intel": "social",
    # data_science_intel.py: 15 arms
    "paperswithcode_intel": "work",
    "wandb_intel": "work",
    "roboflow_intel": "work",
    "colab_intel": "work",
    "datahub_intel": "work",
    "data_world_intel": "work",
    "mode_analytics_intel": "work",
    "hex_intel": "work",
    "deepnote_intel": "work",
    "observable_intel": "work",
    "neptune_ai_intel": "work",
    "mlflow_intel": "work",
    "towards_data_science_intel": "work",
    # --- outdoor_adventure_intel.py: 15 outdoor/climbing/hiking/skiing arms ---
    "mountain_project_intel": "social",
    "theCrag_intel": "social",
    "summit_post_intel": "social",
    "peakbagger_deep_intel": "social",
    "hikr_org_intel": "social",
    "gaiagps_intel": "social",
    "outdooractive_intel": "social",
    "trailhead_intel": "social",
    "backcountry_intel": "social",
    "rei_intel": "social",
    "bivouac_intel": "social",
    "snowbrains_intel": "social",
    "powder_intel": "social",
    "surfline_intel": "social",
    "gripped_intel": "social",
    # --- photo_sharing_intel.py: 15 photo sharing/photography community arms ---
    "fivehundredpx_intel": "social",
    "flickr_deep_intel": "social",
    "smugmug_intel": "social",
    "zenfolio_intel": "social",
    "photo_net_intel": "social",
    "onex_intel": "social",
    "gurushots_intel": "social",
    "lomography_intel": "social",
    "dpreview_intel": "social",
    "photographytalk_intel": "social",
    "digitalrev_intel": "social",
    "pixelz_intel": "social",
    "gopro_intel": "social",
    "dji_intel": "social",
    "natgeo_intel": "social",
    # --- hr_recruiting_intel.py: 15 HR/recruiting/talent/job platform arms ---
    "toptal_intel": "work",
    "indeed_profile_intel": "work",
    "hired_intel": "work",
    "angel_list_intel": "work",
    "dice_intel": "work",
    "monster_intel": "work",
    "ziprecruiter_intel": "work",
    "glassdoor_profile_intel": "work",
    "linkedin_recruiter_intel": "work",
    "behance_work_intel": "work",
    "portfolio_box_intel": "work",
    "coroflot_intel": "work",
    "creativepool_intel": "work",
    "carbonmade_intel": "work",
    "about_me_intel": "work",
    # music_dj_intel.py: 15 arms
    "djtechtools_intel": "social",
    "landr_intel": "social",
    "soundbetter_intel": "social",
    # --- genealogy_dna_intel.py: 15 genealogy/ancestry/DNA arms ---
    "ancestry_intel": "personal", "findagrave_intel": "personal",
    "wikitree_intel": "personal", "familysearch_intel": "personal",
    "geni_intel": "personal", "myheritage_intel": "personal",
    "werelate_intel": "personal", "billiongraves_intel": "personal",
    "geneanet_intel": "personal", "gramps_intel": "personal",
    "chronicling_intel": "personal", "fold3_intel": "personal",
    "newspapers_intel": "personal", "archives_intel": "personal",
    "familyecho_intel": "personal",
    # food_cooking_intel.py: 15 arms
    "bon_appetit_intel": "social",
    "food_network_intel": "social",
    "tasty_intel": "social",
    "yummly_intel": "social",
    "spoonacular_intel": "social",
    "tripadvisor_food_intel": "social",
    # home_diy_intel.py: 15 arms
    "architectural_digest_intel": "social",
    "design_milk_intel": "social",
    "dezeen_intel": "social",
    "archdaily_intel": "social",
    "freshome_intel": "social",
    "instructables_intel": "social",
    "hackaday_intel": "social",
    "adafruit_intel": "social",
    "thingiverse_intel": "social",
    "printables_intel": "social",
    "cults3d_intel": "social",
    # mental_health_intel.py: 15 arms
    "betterhelp_intel": "personal",
    "talkspace_intel": "personal",
    "psychologytoday_intel": "personal",
    "therapist_intel": "personal",
    "goodtherapy_intel": "personal",
    "calm_intel": "personal",
    "headspace_intel": "personal",
    "happify_intel": "personal",
    "moodfit_intel": "personal",
    "sanvello_intel": "personal",
    "youper_intel": "personal",
    "woebot_intel": "personal",
    "resilience_intel": "personal",
    "nami_intel": "personal",
    "verywellmind_intel": "personal",
    # --- polyglot_language_intel.py: additional arms not yet registered ---
    "speaky_intel": "social", "lang8_intel": "social", "lernu_intel": "social",
    "esperanto_intel": "social", "anki_intel": "social",
    "rosetta_stone_intel": "social", "babbel_intel": "social",
    "forvo_intel": "social", "omniglot_intel": "social", "fluentin3months_intel": "social",
}

# Starting scores. A registration keyed to the address confirms on its own, so it pays
# immediately; a 3000-host sweep pays in confirmed accounts but costs most of a minute;
# a dork pays only after its candidates are fetched and checked, so it starts low.
YIELD_PRIOR = {
    "user_scanner": 0.90,     # email-keyed registration: a line on its own
    "github_commits": 0.85,   # the address in commit metadata is the strongest anchor
    "gravatar": 0.70, "pgp": 0.55, "keyserver": 0.55,
    "github": 0.70, "keybase": 0.55, "bluesky": 0.50, "mastodon": 0.45,
    "hackernews": 0.40, "stackexchange": 0.40, "telegram": 0.35, "reddit": 0.35,
    "npm": 0.40, "gitlab": 0.40, "dockerhub": 0.35, "devto": 0.30,
    "wmn": 0.45, "sherlock": 0.40, "maigret": 0.15,   # measured: maigret has not paid yet
    "instagram": 0.60, "twitter_profile": 0.55, "tiktok_profile": 0.45,
    "snapchat_profile": 0.35, "telegram_profile": 0.40, "youtube_profile": 0.50,
    "reddit_profile": 0.45, "medium_profile": 0.30, "twitch_profile": 0.35,
    "pinterest_profile": 0.25, "scrape_url": 0.50, "emailrep": 0.65,
    "social_dorks": 0.30, "bio_dorks": 0.25, "dorks": 0.25, "brave": 0.20,
    "hudsonrock": 0.30, "xposedornot": 0.30, "xposedornot_analytics": 0.20,
    "leakcheck": 0.20, "mail_posture": 0.10, "recovery_probe": 0.25,
    "holehe": 0.75,  # 121 email-keyed checks; yields multiple proved accounts per run
    "social_analyzer": 0.40,  # 300-site sweep; body-named only, needs 2nd source
    "maigret": 0.45,         # 1500-site sweep; tag-prioritised, body-named
    "linkedin_deep": 0.60, "reddit_deep": 0.55, "spotify_deep": 0.30,
    "github_orgs": 0.70, "github_repos_stats": 0.65,
    "wayback": 0.55, "wayback_profile": 0.55, "github_social_graph": 0.60, "reddit_activity": 0.65,
    "paste_search": 0.50,
    "nexfil": 0.40, "socialscan": 0.65,
    "osrf": 0.35,   # 167 niche platforms; some dead but unique reach
    "deep_dorks": 0.45,  # targeted dorks: documents, pastes, leaked data
    "email_hunter": 0.55,  # work email pattern generation + gravatar/github validation
    "data_broker": 0.65,   # data broker presence check â€” high value for self-audit
    "github_search": 0.70,  # GitHub code/commit search â€” email_keyed evidence
    "telegram_deep": 0.55,  # Telegram channel/account deep check + TGStat stats
    "pypi_npm": 0.50,       # PyPI/npm packages reveal real name, email, homepage
    "specialist": 0.40,     # 29 specialist platforms: Codeforces, LeetCode, Strava, etc.
    "dns_recon": 0.80,      # DNS recon: MX/TXT/NS records reveal email provider + services
    "bio_fingerprint": 0.60,  # bio text cross-platform fingerprinting
    "ip_intel": 0.90,         # IP geolocation + Shodan attack surface + PTR
    "news_dorks": 0.55,       # news/media/gov dorks: conference talks, patents, press releases
    "whois_pivot": 0.45,      # reverse WHOIS: find all domains registered to this email
    "gmail_osint": 0.70,      # Gmail: YouTube channel, Google Scholar, Gravatar, Google Play
    "github_extended": 0.80,  # GitHub: SSH/GPG keys, events timeline, timezone, sensitive gists
    "avatar_search": 0.65,    # avatar reverse image: TinEye, Google, Yandex, extract numeric IDs
    "stackoverflow_deep": 0.65,  # Stack Overflow: profile, top 20 answer tags, LLM bio analysis
    "medium_deep": 0.50,         # Medium: articles, bio, Twitter link, LLM bio analysis
    "fediverse_search": 0.35,    # Mastodon/fediverse: 8 major instances, profile fields
    "google_maps_reviews": 0.55, # Google Maps: Local Guide profile, review count, location
    "phone_deep": 0.75,          # Phone OSINT: country, carrier, WhatsApp/Telegram, Indian ops
    "paste_intel": 0.65,         # Paste site search: psbdmp.ws, GitHub code, IntelX free
    "activity_clock": 0.60,      # Activity clock: timezone + behavior from Reddit/GitHub timestamps
    "username_permutation": 0.80, # Username permutation: generate handle candidates from email/name
    "breach_timeline": 0.70,      # Breach timeline: BreachDirectory, HIBP domain, BreachCheck
    "corporate_intel": 0.65,      # Corporate intel: Clearbit domain, Hunter.io email format, MX
    "hackernews_deep": 0.70,      # HackerNews deep: karma, about links, top posts, tech expertise
    "bluesky_deep": 0.65,         # Bluesky deep: AT Protocol profile, posts, lists, labelers
    "github_commits": 0.85,       # GitHub commit email harvest: real email from PushEvent stream
    "pkg_author": 0.75,           # Package author: npm, PyPI, RubyGems, crates.io â†’ real email
    "cms_author": 0.60,           # CMS author: WordPress.com, Substack, Hashnode profiles
    "leetcode_profile": 0.65,     # LeetCode: real name, company, school, country + Codeforces, CodeChef
    "gaming_deep": 0.60,          # Gaming deep: Roblox, Xbox, Steam extended, Epic Games
    "academic_search": 0.60,      # Academic search: Semantic Scholar, arXiv, ResearchGate
    "gravatar_osint": 0.90,       # Gravatar: email â†’ avatar, real name, linked accounts, bio
    "social_links": 0.80,         # Social link pivot: scrape website â†’ extract all social handles
    "telegram_channel": 0.65,     # Telegram channel/group: name, bio, links, email, post count
    "appstore_lookup": 0.55,      # App Store/Google Play: developer name, website, apps
    "wayback_email": 0.65,        # Wayback Machine: historical archives of email/username mentions
    "crt_email": 0.70,            # CT logs: email SAN extraction, subdomain enumeration
    "youtube_deep": 0.70,         # YouTube channel deep: bio, links, email, subscriber count
    "instagram_osint": 0.75,      # Instagram: full name, bio, website, business email, user ID
    "tiktok_deep": 0.65,          # TikTok: nickname, bio, region, bio link, user ID
    "linkedin_public": 0.80,      # LinkedIn public: name, title, company, location, education
    "email_pattern_gen": 0.70,    # Email pattern generator: name + domain â†’ corporate email candidates
    "spotify_artist": 0.60,       # Last.fm/SoundCloud/Bandcamp: real name, country, music presence
    "pinterest_deep": 0.70,       # Pinterest: full name, bio, website, location, verification status
    "twitch_deep": 0.70,          # Twitch: GQL API â†’ bio, social links, panels, Discord, email
    "webmention_search": 0.55,    # Web mention: DuckDuckGo infobox, Marginalia, Common Crawl
    "github_sponsors": 0.65,      # GitHub Sponsors + Open Collective + Ko-fi profiles
    "keybase_proofs": 0.85,       # Keybase: cryptographic proofs linking multiple accounts
    "email_header_analysis": 0.80, # Email: provider, MX, SPF/DMARC, AbstractAPI validation
    "gitlab_extended": 0.75,       # GitLab: full profile, name, org, job title, projects
    "bitbucket_profile": 0.65,     # Bitbucket: display_name, location, repos, language breakdown
    "devto_profile": 0.80,         # DEV.to: name, bio, explicit GH/Twitter links, tech tags
    "stackoverflow_deep": 0.80,    # Stack Overflow: rep, top tags, SE site network, about_me
    "medium_profile": 0.65,        # Medium: writer name, bio, Twitter link, article topics
    "product_hunt": 0.75,          # Product Hunt: startup founder headline, employer, products
    "npm_extended": 0.75,          # npm: author emails, GitHub/Twitter links, tech keywords
    "instagram_graph": 0.70,       # Instagram: extended bio, email extraction, linktree expansion
    "tumblr_profile": 0.60,        # Tumblr: blog title, description links, post tags
    "quora_profile": 0.75,         # Quora: requires real name, employer, education, credentials
    "github_advanced": 0.85,       # GitHub: GPG email, SSH keys, gist metadata, stars topics
    "google_scholar": 0.75,        # Google Scholar: affiliation, interests, citations, homepage
    "snapchat_profile": 0.60,      # Snapchat: display name, profile existence
    "reddit_advanced": 0.75,       # Reddit: comment history, location/employer self-disclosures
    "discord_lookup": 0.65,        # Discord: vanity invite, server name, Disboard lookup
    "telegram_advanced": 0.70,     # Telegram: enhanced channel stats, TGStat, bot detection
    "domain_advanced": 0.80,       # Domain: BuiltWith tech, Wayback first seen, email harvest
    "vimeo_profile": 0.60,         # Vimeo: creator name, location, bio, website
    "flickr_profile": 0.65,        # Flickr: real name, location, timezone, bio
    "strava_lookup": 0.70,         # Strava: real name, location, club memberships (location signal)
    "chess_profiles": 0.65,        # Chess.com + Lichess: real name, location, country, Twitch link
    "glassdoor_intel": 0.70,       # Clearbit + LinkedIn + Crunchbase: company domain, HQ, industry
    "design_platforms": 0.65,      # Behance + Dribbble: name, location, company, occupation, website
    "music_platforms": 0.65,       # SoundCloud + Bandcamp + Last.fm: name, location, country
    "sports_identity": 0.60,       # Peloton + AllTrails: name, location, Instagram/Twitter links
    "tryhackme_htb": 0.70,         # TryHackMe + HackTheBox: country, team (employer), badges
    "wellfound_profile": 0.80,     # Wellfound: startup founder name, headline, employer, GH/LI/TW
    "github_org_intel": 0.80,      # GitHub org: org name, location, email, public members, user orgs
    "mastodon_deep": 0.75,         # Mastodon: 10 instances, fields (email/website/employer verified!)
    "huggingface_deep": 0.85,      # HuggingFace: fullname, company, Twitter/GitHub links, orgs
    "github_pages_intel": 0.80,    # GitHub Pages: name, email, LinkedIn/Twitter links, custom domain
    "internet_archive_deep": 0.60, # Archive.org: CDX mentions, text search, TV captions
    "peerlist_profile": 0.80,      # Peerlist: name, company, tech stack, explicit social links + read.cv experience history
    "email_intel_advanced": 0.90,  # Email: name extraction, disposable check, Gravatar hash, HIBP domain
    "pinterest_deep": 0.70,        # Pinterest: full_name, bio, verified website (tier=1), location, boards
    "roblox_gaming": 0.65,         # Roblox: profile ID + bio (email mining) + itch.io dev profile
    "telegram_username_search": 0.75,  # Fragment.com TON wallet, TGStat stats, t.me description links
    "domain_emails": 0.85,         # Hunter.io email format + team page scrape + crt.sh SANs
    "linkedin_company": 0.70,      # LinkedIn company page: size, industry, HQ + Crunchbase description
    "image_dorks": 0.75,           # Gravatar avatar existence, GitHub/Reddit avatar URLs, reverse image dork links
    "cashapp_venmo": 0.80,         # CashApp real name (financial accountability), PayPal.me, Ko-fi
    "academia_platforms": 0.65,    # Academia.edu + ResearchGate + Semantic Scholar + ORCID
    "github_contributions": 0.90,  # GitHub events: commit emails (noreply bypass!), real names, orgs, timezone
    "dns_history": 0.80,           # DNS A/NS records + IP geolocation + hosting provider + subdomains
    "social_follower_intel": 0.80, # GitHub following list (orgs=employer pivot), Twitter follower count
    "phone_intel": 0.85,           # Phone carrier lookup, country/region, area code city (passive only)
    "substack_ghost": 0.75,        # Substack public profile API + newsletter + Hashnode GraphQL
    "replit_codepen": 0.70,        # Replit (fullName, org, school, Twitter, GitHub) + CodePen + Glitch
    "artstation_deviantart": 0.80, # ArtStation quick.json (name, headline, employer!), DeviantArt
    "linktree_bio": 0.90,          # Linktree API + Beacons + About.me: all platforms â†’ wildfire pivot
    "calendly_intel": 0.80,        # Calendly title "Name | Job at Company" + timezone (geo!); Cal.com API
    "kick_odysee": 0.70,           # Kick.com JSON (name, bio, all social links); Odysee; Rumble
    "freecodecamp_credly": 0.70,   # fCC public API (name, GitHub link, certs) + Credly badge timeline
    "ens_web3": 0.75,              # ENS .eth records (email, twitter, github, url) + Etherscan labels
    "indiehackers_lobsters": 0.80, # IndieHackers API (name, company, revenue) + Lobste.rs (email in about!) + HN about
    "etsy_gumroad": 0.75,          # Etsy owner name + location + email, Gumroad name, Patreon full_name
    "vk_regional": 0.80,           # VK keyless API: real name, employer, university, city, home town, website
    "podcast_rss": 0.85,           # iTunes search + RSS itunes:owner email/name extraction (goldmine!)
    "domain_threat_intel": 0.80,   # Shodan InternetDB (open ports, CVEs), URLhaus (malware), ThreatFox
    "opensea_nft": 0.70,           # OpenSea ETH address, name, Twitter; Foundation; Zora
    "people_search": 0.75,         # ThatsThem (emailâ†’name), TruePeopleSearch, Spokeo (data broker exposure)
    "github_gist_intel": 0.85,     # GitHub Gist content: email in configs, SSH key comments; Sourcehut profile
    "url_seed_handler": 0.95,      # URL â†’ handle+platform extraction + OG profile scrape (gateway arm)
    "document_dorks": 0.75,        # SlideShare (name+employer+LinkedIn!), Scribd profile
    "gaming_identity": 0.65,       # PSN trophies+country, Xbox gamerscore, Rockstar, GOG
    "music_publishing": 0.70,      # Bandcamp email+name, Last.fm realname+country, MusicBrainz, Mixcloud
    "whois_deep": 0.80,            # WHOIS registrant: name, email, phone, org via HackerTarget + RDAP
    "email_header_intel": 0.70,    # Email pattern generation + Gravatar hash verification
    "dating_platforms": 0.55,      # OkCupid (keyless!): age, location, education; POF; Badoo
    "professional_networks": 0.75, # Crunchbase person: name, employer, education, Twitter; Xing
    "cloud_storage_intel": 0.70,   # JSFiddle, CodeSandbox (GitHub link!), Trello name, Notion profile
    "cv_resume_intel": 0.85,       # JSON Resume registry (email, phone, full work history!), VisualCV
    "ip_geolocation": 0.85,        # ip-api.com: country+city+ISP+type(residential/mobile/datacenter)
    "handle_cross_check": 0.75,    # 20-platform parallel presence check (Behance, Kaggle, Codeforces, etc.)
    "instagram_deep": 0.85,        # Instagram business email/phone/location, display name, SocialBlade rank
    "twitter_deep": 0.85,          # Nitter: real name, location, website, bio email; joined date
    "github_advanced2": 0.85,      # Profile README: email, URLs; oldest issue date; npm packages
    "ssl_certificate": 0.75,       # crt.sh: org name from cert, email SANs, EV verification
    "github_deep_search": 0.80,    # Code search: .gitconfig user.name, package.json author, copyright
    "telegram_advanced2": 0.80,    # t.me/s/ preview: name, member count, links, emails; TGStat stats
    "linkedin_intel": 0.80,        # LI og:title: real name, job title, company, location, connections
    "tiktok_intel": 0.80,          # TikTok oEmbed + scrape: display name, followers, bio emails/links
    "youtube_deep": 0.85,          # oEmbed + RSS: channel name, joined date, country, email from about
    "dns_history": 0.75,           # ThreatCrowd: historical IPs, DNS emails; Circl.lu PassiveDNS
    "reddit_deep": 0.80,           # Reddit JSON API: karma, age, subreddit location/work/tech signals
    "email_provider_intel": 0.85,  # MX provider, Gravatar real name/location/accounts, name hint
    "strava_fitness": 0.65,        # Strava OG: real name, city; AllTrails, Komoot
    "devto_hashnode": 0.85,        # dev.to API: name, location, GitHub; Hashnode GraphQL; Medium
    "image_search": 0.70,          # Keybase proofs (cryptographic!); GitHub avatar ID; Gravatar
    "npm_pypi_intel": 0.80,        # npm maintainer search; PyPI author email; RubyGems; NuGet
    "pinterest_intel": 0.75,       # Pinterest full_name, location, website_url, board analysis
    "internet_archive_deep": 0.80, # Wayback: snapshot count, first seen date, historical emails
    "discord_intel": 0.60,         # Disboard: servers matching handle; discord.gg vanity; DiscordLookup
    "corporate_registry": 0.65,    # OpenCorporates: company registration, officers, address
    "geo_intel": 0.70,             # Nominatim geocode: lat/lon, country, timezone
    "email_deep": 0.90,            # Disposable check, name hints, Gravatar, domain emit, HIBP count
    "phone_deep": 0.75,            # Country from prefix, spam reputation, Truecaller name lookup
    "image_dorks": 0.70,           # Picuki (Instagram public viewer), Flickr, 500px, Imgur
    "payment_intel": 0.75,         # PayPal.me real name, Venmo, Ko-fi, BuyMeACoffee, OpenCollective
    "osint_frameworks": 0.70,      # InstantUsername bulk platform check; Epieos Google account
    "mastodon_search": 0.80,       # Mastodon keyless API + cross-instance search
    "bluesky_deep": 0.80,          # ATProto DID resolution, profile, alsoKnownAs handles
    "mastodon_handle_deep": 0.75,  # Mastodon keyless API, fields, bio emails
    "telegram_groups_intel": 0.80, # T.me preview, TGStat analytics, channel description
    "github_actions_intel": 0.70,  # CI workflows: Docker Hub, cloud providers, emails
    "domain_footprint": 0.75,      # BuiltWith tech stack, SpyOnWeb, SimilarWeb, Wayback age
    "email_validation_deep": 0.90, # Microsoft GetCredentialType, GitHub email search, Gravatar
    "leetcode_codeforces": 0.80,   # LeetCode realName/company/school, Codeforces name/org
    "github_commits_deep": 0.85,   # Public events commit emails, co-author extraction
    "rss_feed_intel": 0.80,        # Medium/Substack/GitHub Pages feed: author name+email
    "instagram_threads": 0.75,     # Threads (Meta), Farcaster, Nostr profiles
    "email_breach_intel": 0.85,    # GitHub code search, psbdmp, XON analytics, BreachDir
    "handle_history": 0.70,        # GitHub account age, Wayback first-seen, permutations
    "cv_intel": 0.80,              # JSON Resume registry, GitHub README career, Wellfound
    "domain_registration": 0.75,   # RDAP contacts, ViewDNS reverse IP, co-hosted domains
    "telegram_bot_intel": 0.60,    # T.me bot page, BOTList, creator detection from desc
    "email_account_intel": 0.85,   # ProtonMail PGP, Zoom SSO, Calendly, HIBP
    "github_org_deep": 0.80,       # Org email/website, member graph, tech stack
    "phone_carrier_intel": 0.65,   # Country from prefix, 800notes reports, carrier
    "workplace_intel": 0.75,       # Clearbit company, Hunter.io email pattern, logo confirm
    "apple_developer_intel": 0.65, # App Store seller name, developer website, app lookup
    "internet_identity": 0.80,     # IPinfo, Shodan InternetDB, GreyNoise community
    "github_stars_intel": 0.75,    # Stars interest graph, gist emails, following network
    "newsletter_intel": 0.75,      # Substack API author name, Beehiiv, Buttondown, Luma
    "academic_deep": 0.80,         # ResearchGate, OpenAlex institution, DBLP, arXiv
    "image_intel": 0.75,           # GitHub avatar ID â†’ user, Gravatar profile, Twitter CDN
    "domain_subdomain": 0.80,      # HackerTarget + JLDC + crt.sh passive subdomain enum
    "email_header_deep": 0.70,     # Parse email headers: IP, mailer, DKIM domain
    "social_media_archive": 0.75,  # Wayback first-seen dates, archive.today, Pushshift
    "product_intel": 0.75,         # ProductHunt, IndieHackers, HN Show HN, Kickstarter
    "forum_intel": 0.80,           # StackExchange network + Lobsters + HackerNews Algolia + Discourse
    "dns_pivot": 0.85,             # DNS TXT verifications, MX provider, NS host, zone transfer
    "github_ecosystem": 0.80,      # FUNDING.yml, profile README, contribution graph
    "breach_intel_deep": 0.80,     # XposedOrNot details, LeakCheck, Psbdmp, IntelX
    "url_seed_deep": 0.90,         # Parse any profile URL â†’ extract platform + handle
    "gaming_deep2": 0.70,          # Steam XML, PSNProfiles, GOG, op.gg League of Legends
    "music_deep": 0.70,            # SoundCloud oEmbed, Last.fm, Bandcamp, Mixcloud
    "domain_cert": 0.85,           # crt.sh CT logs, cert org name, historical SANs
    "handle_permute": 0.65,        # Handle permutations: check GitHub/PyPI for variants
    "financial_intel": 0.70,       # ENS text records, Gitcoin, BuyMeACoffee, Coindrop
    "journalist_intel": 0.65,      # Muck Rack, Guardian test API, Bloomberg, AllSides
    "osint_aggregator": 0.80,      # Keybase proofs (cryptographic!), GitHub search, InstantUsername
    "dossier_builder": 0.95,       # Synthesis arm â€” aggregates all collected findings
    "dating_deep": 0.50,           # OKCupid public profiles, POF â€” low yield by design
    "telegram_deep2": 0.80,        # t.me preview, TGStat analytics, Telemetr.io
    "domain_history": 0.80,        # HackerTarget WHOIS, Wayback first crawl, ICANN RDAP
    "llm_enrichment": 0.90,        # Groq LLM bio parsing + regex fallback; always extracts facts
    "llm_profile_scraper": 0.80,  # LLM extracts real name from Instagram/LinkedIn HTML
    "llm_profile_extractor": 0.75, # LLM extracts structured data from personal websites
    "llm_bio_extractor": 0.80,     # LLM extracts fields from GitHub/Twitter bios
    "llm_breach_extractor": 0.70,  # LLM identifies breach metadata from paste sites
    "people_intel": 0.70,          # Wikipedia/Wikidata, OpenSanctions PEPs, Companies House UK, SEC
    "instagram_deep2": 0.80,       # Instagram og:title fullname, bio links, Social Blade
    "tiktok_deep2": 0.80,          # TikTok oEmbed name (keyless!), og:title, bio links
    "email_domain_intel": 0.85,    # Clearbit company, Gravatar hash, ProtonMail PGP, OpenPGP
    "osint_dorker": 0.75,          # Brave Search dorks: email/name/handle â†’ LinkedIn/GitHub pivots
    "github_social_intel": 0.80,   # GPG key emails(!), org memberships, event timezone analysis
    "twitter_social_intel": 0.80,  # oEmbed display name, Nitter bio/location/website
    "phone_deep": 0.70,            # E.164 country lookup, CallerID carrier, TruePeopleSearch (US)
    "reddit_social_intel": 0.80,   # Reddit user API: account age, subreddit activity, timezone
    "linkedin_deep": 0.75,         # LinkedIn og:title: full name + job title + company
    "github_email_extractor": 0.90, # GitHub PushEvent commit emails â€” REAL emails from git history!
    "domain_pivot": 0.85,          # DNS MX provider, crt.sh subdomains, SPF TXT analysis
    "email_permutation_intel": 0.80, # Gravatar hash verify + Microsoft GetCredentialType probe
    "paste_deep": 0.70,            # GitHub gists analysis, Pastebin profile, email in gist search
    "wayback_intel": 0.80,         # Wayback CDX: profile history, archive dates, old email extraction
    "github_advanced3": 0.90,      # Profile README email/links, GitHub Pages site, CITATION.cff
    "fediverse_deep": 0.70,        # Top Mastodon instances API: display name, bio, fields
    "namecheck_deep": 0.75,        # 10 platforms: HuggingFace, Kaggle, Replit, Dribbble + name extraction
    "email_intel_deep": 0.90,      # Gravatar JSON (linked socials!), EmailRep, OpenPGP name extraction
    "people_search_deep": 0.60,    # TruePeopleSearch + FastPeopleSearch US public records
    "ip_intel_deep": 0.90,         # ip-api geolocation+ISP, InternetDB open ports+CVEs, BGPView ASN
    "blog_intel": 0.65,            # GitHub Pages, Substack, Hashnode, RSS feed author email extraction
    "tech_stack_intel": 0.80,      # HTTP headers + HTML generators â†’ hosting/framework/employer
    "npm_deep": 0.75,              # NPM maintainer search â†’ author email, PyPI profile, RubyGems
    "academic_intel": 0.70,        # Semantic Scholar affiliation+hIndex, ORCID, DBLP, CrossRef
    "social_graph_intel": 0.85,    # Keybase reverse lookup: GitHub/Twitter â†’ all verified identities!
    "osint_frameworks_deep": 0.75, # WMN-style: HackerNews, AngelList, GitLab, Twitch, Steam, Duolingo
    "dossier_deep": 0.80,          # About.me (name+bio), Linktree (linked accounts!), Gravatar handle
    "image_reverse_intel": 0.85,   # GitHub permanent user_id from avatar, Unavatar multi-platform
    "handle_cross_intel": 0.70,    # Peerlist, IndieHackers, BuyMeACoffee, Patreon, ReadCV
    "telegram_intel_deep": 0.80,   # t.me bio, TGStat stats, subscriber count, bio links
    "crunchbase_intel": 0.75,      # HackerNews user (email in bio!), ProductHunt, Wellfound
    "discord_intel": 0.80,         # discord.bio (name, location, birthday!), API endpoint
    "github_contributions_intel": 0.85, # GitHub orgs (employer!), starred languages/interests
    "email_breach_intel": 0.70,    # EmailRep (social profiles!), Leakcheck breach metadata
    "youtube_deep": 0.80,          # Channel name, channel ID, linked social accounts in About
    "pinterest_deep": 0.70,        # Real name from og:title, sender_id from invite URL
    "domain_deep": 0.90,           # HackerTarget DNS+reverseIP (co-hosted!), RDAP dates
    "twitch_deep": 0.75,           # Twitch og:title, SocialBlade (creation date!), Discord invite
    "music_intel": 0.65,           # Last.fm real name + country, SoundCloud display name
    "gaming_intel": 0.80,          # Steam XML realname + country + steam64 (!!!), PSN profiles
    "forum_intel": 0.75,           # Dev.to API (github, twitter, location!), Quora (job+edu!)
    "portfolio_intel": 0.70,       # Dribbble (job+company+location!), Behance, ArtStation
    "osint_aggregator": 0.65,      # Usersearch.org multi-platform, FastPeopleSearch relatives
    "location_intel": 0.65,        # Strava (city+country!), AllTrails location data
    "advertising_intel": 0.75,     # iOS App Store publisher (real name + website!), Google Play dev
    "email_provider_intel": 0.85,  # ProtonMail key check, PGP UID real name, O365 autodiscover
    "groq_deep_enrichment": 0.60,  # LLM identity resolution (public figures only, weight=5 slow)
    "certificate_intel": 0.90,     # crt.sh SAN email extraction, HackerTarget SSL org name
    "threat_intel": 0.70,          # OTX pulse count, URLhaus malware host, ThreatFox IOC
    "github_deep2": 0.85,          # GitHub SSH key comment (email!), gist mining
    "instagram_deep3": 0.80,       # Picuki viewer (full name!), IG og:title, mobile UA
    "twitter_deep2": 0.75,         # SocialBlade creation date, Mastodon federated search
    "name_intel": 0.80,            # GitHub name search, OpenCorporates officer (director!), Wikipedia
    "deepweb_intel": 0.70,         # Grep.app code search (email in repos!), Internet Archive
    "photo_intel": 0.80,           # Twitter user ID from avatar URL (permanent!), Instagram CDN
    "corporate_intel2": 0.75,      # Companies House UK officers (DOB!), EDGAR email search
    "wayback_deep": 0.80,          # Wayback CDX: account first-seen dates, historical URLs
    "github_code_search": 0.75,    # GitHub code search: email in public repos!
    "email_dns_intel": 0.85,       # DMARC rua= reporting email (!), SPF provider, MX host
    "tiktok_deep3": 0.70,          # TikTok og: tags (nickname, followers, bio email!)
    "reddit_deep2": 0.80,          # Reddit about.json (creation date!), trophies (veteran year!)
    "linkedin_deep2": 0.70,        # LinkedIn og:title (full name + job title!), company info
    "phone_deep2": 0.80,           # Phone country/region (ITU codes), CallerID basic
    "faceit_intel": 0.75,          # Chess.com (name, country!), Lichess real name (!), FACEIT
    "link_aggregator_intel": 0.80, # Beacons.ai JSON (all linked accounts!), Carrd.co social links
    "newsletter_intel": 0.75,      # Substack publication API (author name + twitter!), Buttondown
    "jobboard_intel": 0.70,        # Wellfound (name + job title!), Malt freelance, Contra
    "ip_intel_deep2": 0.90,        # ipapi.co (ISP + org!), ipwho.is, PTR reverse DNS hostname
    "rss_intel": 0.70,             # Feedly feed search, Medium/WP RSS (name + email in managingEditor!)
    "domain_pivot2": 0.85,         # CIRCL passive DNS (historical IPs!), ARIN RDAP (NOC email!)
    "volunteer_intel": 0.65,       # Open Collective JSON (name, twitter, github!), Meetup og: tags
    "crypto_intel": 0.60,          # ENS .eth resolve (twitter + github + email!), Gitcoin profile, BTC lookup
    "public_records_intel": 0.55,  # FEC donor lookup (address + employer!), CourtListener federal dockets
    "academic_network_intel": 0.75, # ResearchGate (name + institution!), arXiv affiliation, DBLP CS authors
    "data_broker_deep": 0.65,      # PeekYou API (linked accounts + name!), og: fallback
    "art_platform_intel": 0.70,    # ArtStation JSON (name + country + job!), DeviantArt real name, Redbubble
    "travel_intel": 0.60,          # Nomad List JSON (name + current city!), 500px (name + location!), Flickr
    "music_platform_intel": 0.70,  # Mixcloud API (name + country + city + bio!), Bandcamp, Genius
    "devops_intel": 0.85,          # Docker Hub (name + location + company!), Crates.io (name!), Hex.pm (email!)
    "influencer_intel": 0.65,      # Ninjalitics Instagram analytics (keyless!), Collabstr (real name!)
    "fediverse_intel": 0.75,       # Mastodon API (display name + bio + verified links + email!), Pixelfed
    "handle_variation_intel": 0.70, # Duolingo API (display name!), Letterboxd, Goodreads, Wattpad
    "email_account_intel": 0.80,   # Keybase social proofs (!!), Gravatar JSON (social links + location!)
    "gaming_intel": 0.75,          # Steam XML (realname + location!), Roblox API (displayName!), Minecraft UUID, PSNProfiles
    "forum_intel": 0.75,           # Dev.to API (name + location + twitter + github!), Discourse, Lobsters
    "domain_deep_intel": 0.90,     # DNS TXT (verification tokens!), MX (email provider!), URLVoid (IP+ASN)
    "social_sharing_intel": 0.65,  # Product Hunt (real name!), Indie Hackers (name + bio!), VK (name!), Pinboard
    "dating_app_intel": 0.55,      # WordPress.com API (real name!), Tumblr API (description!), VSCO, Blogspot
    "professional_intel": 0.70,    # MuckRack (journalist name + title!), Crunchbase, Fiverr, Upwork (name + title!)
    "location_intel": 0.65,        # AllTrails (real name!), Foursquare (name + city!), TripAdvisor, Strava
    "email_provider_intel": 0.85,  # ProtonMail key check (confirmed!), Microsoft realm (Managed/Federated!), Gmail gxlu
    "namecheck_intel": 0.70,       # Ko-fi (real name!), Read.cv (name + bio!), Peerlist, Replit
    "newsletter_deep_intel": 0.70, # Patreon (real name!), Gumroad (real name!), Leanpub (author + readers!), BMAC
    "opensource_intel": 0.80,      # RubyGems (email + name!), CPAN (author name!), Packagist, npm author
    "social_graph_deep": 0.75,     # GitHub org memberships (employer!), GitHub following, Bluesky graph
    "iot_intel": 0.70,             # AlienVault OTX (threat reputation!), GreyNoise (scanner?), URLhaus (malware?)
    "alt_social_intel": 0.65,      # Ello API (real name + location!), Clubhouse (name!), Rumble, Odysee
    "regional_social_intel": 0.60, # Xing (German - real name!), OK.ru (Russian - real name!), VK, Taringa
    "hobby_intel": 0.70,           # Dribbble (real name + city!), Behance (name!), StockTwits (name + location!), Figma
    "public_record_deep": 0.80,    # NPI healthcare registry (name + address + specialty!), NSF grants (academic + researcher!)
    "email_forensics": 0.85,       # Cash App (real name!), PayPal.me (name!), email username decomposition + academic domain
    "telegram_deep_intel": 0.80,   # Telegram profile (name + bio!), channel subscriber count!, bot detection
    "instagram_deep4": 0.75,       # Picuki (followers + bio!), Gramhir (display name!)
    "geospatial_intel": 0.70,      # OpenStreetMap contributor (name + edit history!), ipapi.co enrichment
    "crypto_deep_intel": 0.60,     # OpenSea (twitter + username!), DeBank (portfolio value!), BitInfoCharts
    "snapchat_deep_intel": 0.80,   # /add/ page has REAL NAME + subscriber count in og:title!
    "medium_deep_intel": 0.85,     # ?format=json has twitter + website fields! RSS has full author name!
    "youtube_deep_intel": 0.80,    # /about tab â†’ website + social links + country + joined date!
    "tiktok_deep4": 0.90,          # Official TikTok oEmbed gives REAL NAME, no auth needed!
    "pinterest_deep_intel": 0.90,  # Pinterest v3 API: full_name + location + website + follower count!
    "quora_intel": 0.85,           # Quora always uses real names â†’ og:title is reliable identity!
    "url_intel": 0.95,             # URL profile pivot: extract handle + platform + og: metadata
    "photo_sharing_intel": 0.75,   # Flickr + 500px + Unsplash all use real names in og:title!
    "video_platform_intel": 0.80,  # Vimeo v2 API (name + location!), Dailymotion API (fullname + country!)
    "music_streaming_intel": 0.85, # SoundCloud v2 resolve (full_name + city + country! keyless!)
    "sports_intel": 0.75,          # Chess.com API (name + country!), Peloton API (name + location!)
    "podcast_intel": 0.70,         # Apple Podcasts iTunes search (artist name!), Anchor.fm show metadata
    "developer_identity_intel": 0.80, # PyPI profile (real name!), Hackage API (email!), npm profile (name!)
    "food_intel": 0.70,            # Allrecipes profile + Cookpad (REAL NAME!), Zomato user
    "ecommerce_intel": 0.75,       # Redbubble + Society6 + Poshmark all expose real names!
    "education_intel": 0.75,       # Udemy (name + students count!), Khan Academy (name!), Codecademy
    "gov_records_intel": 0.60,     # FCC ham radio (real name + callsign!), FEC campaign finance (name + city!)
    "domain_history_intel": 0.70,  # SimilarWeb (traffic rank!), BuiltWith (tech stack!), Netcraft (hosting!)
    "financial_intel": 0.75,       # Wellfound (role + company!), Kickstarter (name!), YC (batch + company!)
    "healthcare_intel": 0.70,      # Doximity (name + specialty!), Healthgrades (doctor search)
    "career_intel": 0.75,          # Speakerdeck (real name!), SlideShare (real name!), Notist (speaker platform!)
    "newsletter_creator_intel": 0.85, # Substack API (subscriber count + name! keyless!), Beehiiv
    "review_intel": 0.70,          # Trustpilot (real name + location!), G2 (real name + product usage!)
    "web3_intel": 0.70,            # Mirror.xyz (real name!), Foundation.app (real name!), Zora (name!)
    "ai_platform_intel": 0.75,     # Kaggle profile (name + tier!), W&B (name!), Replicate (name!)
    "gaming_deep_intel": 0.75,     # Speedrun.com API (name + country + social links! keyless!)
    "community_intel": 0.80,       # HN Firebase API (bio â†’ real name!), StackExchange API (location + website!)
    "regional_social_intel": 0.65, # VK (real name!), Xing (name + company!), eToro, ResearchGate
    "dating_intel": 0.40,          # Meetup (real name + location!), OkCupid profile check
    "volunteer_nonprofit_intel": 0.70, # Patreon (real name + creator type!), Ko-fi, Buy Me a Coffee, OpenCollective
    "portfolio_intel": 0.75,       # Behance (real name!), Dribbble (real name!), Muck Rack (journalist!)
    "email_infra_intel": 0.90,     # DNS MX/SPF/DMARC â†’ provider + rua_email (DMARC rua leaks real email!)
    "linktree_intel": 0.80,        # Linktree (name + ALL social links!), About.me, Beacons.ai
    "username_search_intel": 0.60, # Namecheckr + Social Searcher cross-platform presence
    "startup_intel": 0.65,         # Crunchbase (name + role!), Indie Hackers (name + MRR!), F6S
    "public_exposure_intel": 0.70, # PeekYou (real name from aggregation!), Spokeo presence check
    "ip_deep_intel": 0.90,         # ip-api.com (geo + VPN/proxy/mobile flags!), GreyNoise (bot detection!)
    "paste_intel": 0.75,           # HackMD (real name!), CodePen (real name + bio!), Glitch (real name!)
    "art_design_intel": 0.75,      # ArtStation API (real name + location + headline keyless!), DeviantArt, Sketchfab
    "journalism_media_intel": 0.60, # TechCrunch (real name!), The Guardian (real name!), Reuters (real name!)
    "fitness_intel": 0.65,         # AllTrails (real name + hike locations!), Runkeeper, MapMyFitness
    "travel_intel": 0.60,          # Nomadlist (real name + city + income!), Polarsteps (name + trips!), Atlas Obscura
    "qa_forum_intel": 0.70,        # Lobste.rs API (GitHub + Twitter + homepage links!), Hackernoon, DZone
    "livestream_intel": 0.65,      # Rumble (real name!), Throne wishlist (real name!), StreamElements API
    "legal_intel": 0.70,           # OpenCorporates API (business registration!), ProPublica Nonprofits, MuckRock
    "music_artist_intel": 0.70,    # MusicBrainz API (real name + country!), Genius (real name!), ReverbNation
    "photo_meta_intel": 0.60,      # Glass photo (real name!), Pixelfed (real name!), ViewBug (real name!)
    "political_intel": 0.50,       # Ballotpedia (politician real name!), The Hill, Politico (journalist!)
    "software_registry_intel": 0.80, # RubyGems API (name + links!), crates.io (name + GitHub!), CocoaPods (name + email!)
    "certification_intel": 0.75,   # Credly (real name + all certs!), Duolingo (name + languages!), Microsoft Learn
    "finance_trading_intel": 0.65, # StockTwits API (real name + location! keyless!), Seeking Alpha, Motley Fool
    "federated_intel": 0.70,       # Mastodon lookup API (real name + profile fields!), Lemmy API (name + website!)
    "micro_blogging_intel": 0.75,  # Bluesky AT Protocol API (real name!), Threads (real name!), Clubhouse (real name!)
    "devops_intel": 0.75,          # Hashnode GraphQL API (real name + social links!), DigitalOcean, Gitea API (email!)
    "encyclopedia_intel": 0.45,    # Wikipedia existence (notable person marker!), Britannica, Geneanet (genealogy)
    "media_aggregation_intel": 0.60,  # Flipboard (real name!), Wakelet (real name!), Scoop.it (real name!)
    "podcast_intel": 0.55,            # iTunes search API (real name!), Mixcloud (real name!), Audiomack
    "marketplace_intel": 0.55,        # Redbubble (real name!), Society6 (real name!), Payhip (real name!)
    "academic_intel": 0.60,           # Semantic Scholar API (real name + institution!), DBLP (CS), Coursera instructor
    "sports_intel": 0.65,             # Chess.com API (real name + country!), Lichess API (real name + links!), ESL Gaming
    "food_recipe_intel": 0.40,        # Allrecipes (real name!), Tasty (real name!), Bon AppÃ©tit (real name!)
    "gov_records_intel": 0.35,        # FEC API (candidate!), FCC licenses (name + address!), EDGAR filings
    "people_search_intel": 0.70,      # TruePeopleSearch, FastPeopleSearch, That'sThem (all public records)
    "phone_deep_intel": 0.80,         # NumLookup API (real name from phone!), opencnam CNAM, WhoCalledMe spam
    "people_search_intel": 0.70,      # TruePeopleSearch, FastPeopleSearch, That'sThem (all public records)
    "link_aggregator_deep_intel": 0.80, # Carrd (real name + all links!), Bento (real name!), Solo.to
    "exposure_aggregator_intel": 0.65,  # Have I Been Sold (data broker!), AlienVault OTX (threat intel!), GreyNoise
    "photo_platform_intel": 0.55,       # 500px (real name!), Unsplash (real name!), SmugMug (real name!)
    "writing_blogging_intel": 0.55,     # Write.as (real name!), Micro.blog (real name!), Svbtle (real name!)
    "gaming_platform_intel": 0.55,      # Itch.io (real name!), GameJolt (real name!), Mod DB (real name!)
    "professional_network_intel": 0.55, # Freelancer.com (real name!), Clarity.fm (real name!), MentorCruise
    "domain_deep_intel": 0.65,          # SpyOnWeb (linked sites via tracking ID!), Wayback CDX (archived pages!), ViewDNS IP history
    "email_deep_pivot_intel": 0.90,     # Email provider fingerprint (privacy/custom domain!), Gravatar (real name!), handle pivot
    "handle_cross_platform_intel": 0.70, # Pinterest (real name!), Vimeo (real name!), Wattpad, Amino
    "app_developer_intel": 0.60,         # iTunes App Store (developer name + website!), Google Play (real name!), Firefox Add-ons
    "social_activism_intel": 0.45,       # Kickstarter (real name!), Indiegogo (real name!), Change.org profile
    "startup_ecosystem_intel": 0.40,     # Forbes contributor (real name!), VentureBeat (real name!), Fast Company
    "health_wellness_intel": 0.35,       # Healthgrades (real name + MD!), TrainingPeaks, Vitals.com (medical pro)
    "document_intel": 0.60,              # Scribd (real name!), Figma (real name!), OSF API (real name + location!)
    "regional_platform_intel": 0.45,     # Taringa (LatAm real name!), Ameba (Japan real name!), Mail.ru (Russia)
    "creator_economy_intel": 0.50,       # VGen commissions (real name!), Boosty (real name!), Fourthwall (real name!)
    "newsletter_platform_intel": 0.55,   # Substack (real name!), Beehiiv (real name!), HEY World (real name!)
    "dating_social_intel": 0.45,         # Meetup (real name + location!), VSCO (real name!), MeetMe (real name!)
    "ecommerce_seller_intel": 0.50,      # Poshmark (real name!), Depop (real name!), Reverb (real name!)
    "travel_location_intel": 0.45,       # TripAdvisor (real name!), AllTrails (real name!), Nomad List
    "finance_crypto_intel": 0.40,        # eToro (real name + portfolio!), TradingView (real name!), Public.com
    "volunteer_nonprofit_intel": 0.45,   # Ko-fi (real name!), Buy Me a Coffee (real name!), Idealist
    "music_artist_intel": 0.45,          # Genius (real name!), Last.fm (real name + listeners!), Discogs
    "fitness_sports_intel": 0.40,        # MapMyRun (real name!), Fitocracy (real name!), Peloton (real name!)
    "diy_maker_intel": 0.45,             # Hackster.io (real name!), Printables (real name!), GrabCAD (real name!)
    "language_learning_intel": 0.40,     # Tandem (real name!), LingQ (real name!), iTalki teacher
    "architecture_design_intel": 0.40,   # Houzz (real name!), 99designs (real name!), Toptal (real name!)
    "parenting_family_intel": 0.35,      # Care.com (real name!), Rover.com (real name!), DailyKos (real name!)
    "activist_legal_intel": 0.35,        # Avvo (real name + bar!), MuckRock (real name!), Super Lawyers
    "gaming_esports_intel": 0.45,        # Start.gg (real name!), Speedrun.com (real name + country!)
    "journalism_media_intel": 0.50,      # Muck Rack (real name + beats!), Clippings.me, AP News
    "photography_visual_intel": 0.50,    # Flickr (real name + location!), ViewBug (real name!), Shutterstock
    "tech_forum_intel": 0.45,            # DZone (real name!), CodeProject (real name!), Smashing Magazine
    "crowdfunding_intel": 0.55,          # Patreon (real name + income!), ProductHunt (real name!), Wellfound
    "realworld_identity_intel": 0.40,    # Xing (real name + job!), PeoplePerHour (real name!), Thumbtack
    "video_streaming_intel": 0.45,       # Rumble (real name!), Dailymotion (real name!), Trovo (real name!)
    "dating_app_intel": 0.35,            # Couchsurfing (real name!), InterNations (real name + nationality!)
    "science_research_intel": 0.55,      # ResearchGate (real name + h-index!), Academia.edu (real name!)
    "political_civic_intel": 0.30,       # Ballotpedia (real name + party!), GovTrack (real name + votes!)
    "coding_challenge_intel": 0.60,      # HackerRank (real name!), CodeChef (real name + institution!), Kattis
    "homeservices_intel": 0.35,          # Zillow agent (real name!), BiggerPockets (real name!), Realtor.com
    "anime_manga_intel": 0.45,           # AniList (real name + country!), Kitsu (real name!), Crunchyroll
    "book_reading_intel": 0.40,          # LibraryThing (real name!), StoryGraph (real name!), BookBub
    "sports_athlete_intel": 0.40,        # Ultimate-Guitar (real name!), SB Nation (real name!), FantasyPros
    "photography_stock_intel": 0.45,     # Pexels (real name + downloads!), Adobe Stock (real name!)
    "food_culinary_intel": 0.45,         # Zomato (real name + location!), Cookpad (real name!), Serious Eats
    "mental_health_intel": 0.30,         # Psychology Today (real name + specialization!), Zocdoc (real name!)
    "startup_funding_intel": 0.40,       # Crunchbase (real name + investments!), TechCrunch (real name!)
    "legal_court_intel": 0.30,           # Justia (real name + bar!), Above the Law (real name!)
    "gaming_achievement_intel": 0.50,    # TrueAchievements (real name!), PSNProfiles (real name!), Exophase
    "academia_scholar_intel": 0.40,      # ORCID (real name + institution!), PhilPeople (real name!)
    "podcast_audio_intel": 0.35,         # Podchaser (real name!), Spreaker (real name!), Audioboom
    "elearning_course_intel": 0.45,      # Udemy (real name + students!), Khan Academy (real name!), Codecademy
    "community_forum_intel": 0.45,       # XDA (real name!), Spiceworks (real name + company!)
    "domain_blogger_intel": 0.45,        # Hashnode (real name!), Vocal.Media (real name!), HubPages
    "art_design_intel": 0.50,            # DeviantArt (real name!), Society6 (real name!), Redbubble
    "finance_investing_intel": 0.40,     # Seeking Alpha (real name!), StockTwits (real name!), Motley Fool
    "tech_news_intel": 0.35,             # The Verge (real name!), Wired (real name!), Ars Technica
    "open_data_intel": 0.50,             # Kaggle (real name!), Hugging Face (real name!), Replit
    "wellness_fitness_intel": 0.30,      # Insight Timer (real name!), Gaia (real name!), ACE Fitness
    "music_production_intel": 0.45,      # ReverbNation (real name + location!), Audiomack, Mixcloud
    "localized_social_intel": 0.35,      # VK (real name!), Taringa! (real name!), Viadeo
    "professional_cert_intel": 0.40,     # Credly (real name + certs!), Credential.net, Trailblazer
    "gaming_tabletop_intel": 0.35,       # BoardGameGeek (real name!), DnDBeyond (real name!), DriveThruRPG
    "genealogy_heritage_intel": 0.25,    # WikiTree (real name + family!), Geni.com (real name!)
    "maker_tools_intel": 0.60,           # Linktree (real name + ALL socials!), Beacons.ai, Webflow
    "collab_project_intel": 0.50,        # Codeberg (real name!), SourceForge (real name!), crates.io
    "final_sweep_intel": 0.40,           # Flipboard (real name!), Flippa (real name!), Scoop.it
    "phone_discovery_intel": 0.35,       # DuckDuckGo dork + FastPeopleSearch for phone from email
    "phone_lookup_intel": 0.70,          # NumLookupAPI + Truecaller + Sync.me carrier+name
    "people_search_intel": 0.50,         # FastPeopleSearch + Spokeo + TruePeopleSearch
    "phone_social_intel": 0.65,          # NumLookupAPI + Truecaller + WhatsApp presence
    "email_phone_pivot": 0.40,           # GitHub bio + Gravatar + Keybase phone extraction
    "maker_tools_link": 0.55,            # Linktree/Beacons from email lead
    "open_data_email": 0.45,             # Kaggle/HuggingFace from email lead
    "india_social_intel": 0.30,          # Koo (real name!), ShareChat (real name!), Naukri (real name!), Internshala
    "entertainment_tracking_intel": 0.45, # Letterboxd (real name!), Trakt (real name!), MAL (real name!), Simkl
    "freelance_marketplace_intel": 0.55, # Fiverr (real name!), Upwork (real name + rate!), Contra, Codementor
    "competitive_coding_intel": 0.60,    # LeetCode (real name!), Codeforces (real name + country!), CodePen, AtCoder
    "speaker_conference_intel": 0.50,    # Sessionize (real name!), SpeakerDeck (real name!), Luma (location!)
    "video_alt_intel": 0.35,             # Kick (real name!), Odysee (real name!), BitChute, Rumble
    "japanese_platform_intel": 0.40,     # Qiita (real name!), Zenn (real name!), Note.com (real name!), BOOTH
    "open_corporate_intel": 0.40,        # Lobsters (real name!), G2 (company role!), Trustpilot (location!)
    "instagram_deep_intel": 0.90,
    "instagram_advanced_intel": 0.92,    # Instagram mobile API + og:title: real name + followers + bio
    "tiktok_advanced_intel": 0.88,       # TikTok oEmbed API + __NEXT_DATA__: real name + followers
    "xon_breach_detail": 0.92,              # XposedOrNot: exact breach names + exact leaked field types (keyless)
    "linkedin_name_intel": 0.85,            # LinkedIn og:title: real name + job title + company
    "job_history_intel": 0.75,
    "pastebin_intel": 0.75,
    "social_proof_intel": 0.80,
    "academic_research_intel": 0.80,
    "huggingface_intel": 0.85,           # HuggingFace API: real name + follower count + model count
    "replit_intel": 0.80,                # Replit API: real name + bio + repl count
    "peerlist_intel": 0.85,              # Peerlist developer portfolio: real name + company + skills
    "opensea_web3_intel": 0.70,          # OpenSea API: real name + ETH address + collections
    "wattpad_bookshelf_intel": 0.75,     # Wattpad + AO3 + FanFiction: author name + story count
    "matrix_fediverse_intel": 0.70,      # Keybase + Matrix: linked social proofs
    "india_identity_intel": 0.70,        # Naukri + Internshala + Workat.tech Indian professional profiles
    "google_account_intel": 0.75,        # Google account existence + YouTube channel link
    "data_broker_intel": 0.72,           # Spokeo + Intelius: real name + age + location
    "real_phone_finder": 0.70,           # FastPeopleSearch + TruePeopleSearch: actual phone regex extraction
    "phone_carrier_lookup": 0.80,        # NumLookup carrier + country + line type
    "whatsapp_intel": 0.65,              # WhatsApp Web profile check        # Instagram og:title real name + API followers + bio â€” highest signal!
    "phone_number_intel": 0.75,          # NumLookupAPI carrier + Truecaller name + Sync.me reverse lookup
    "darkweb_surface_intel": 0.80,       # IntelX + BreachDirectory + DeHashed + LeakCheck â€” dark web exposure count
    "mass_account_checker": 0.85,        # Gravatar hash + Gravatar JSON linked accounts + Spotify + GitHub + Reddit
    "phone_from_email_intel": 0.60,      # EmailRep phone field + FastPeopleSearch + TruePeopleSearch + DDG dork
    "social_graph_account_intel": 0.75,  # 6-platform handle check: Twitter/Instagram/TikTok/YouTube/Reddit/GitHub
    "breach_exposure_intel": 0.85,       # XposedOrNot fields+counts + EmailRep breach flag + BreachDirectory
    "paste_leak_intel": 0.80,            # PSBDMP paste dump + XposedOrNot pastes + Grep.app code exposure
    "dark_patterns_intel": 0.75,         # IntelligenceX index count + Phonebook.cz pivot + LeakPeek + HudsonRock
    "social_media_account_check": 0.90,  # Microsoft NS + Gravatar real name/avatar + GitHub email search
    "real_identity_pivot": 0.70,         # FastPeopleSearch/TruePeopleSearch/PeopleFinder real name+phone
    "google_dork_intel": 0.65,           # DDG HTML dork for phone/resume/CV + DDG instant answer
    "chess_deep_intel": 0.85,            # Chess.com API (real name + rating + country!) + Lichess open API
    "letterboxd_intel": 0.80,            # Letterboxd (real name + film count!) + Trakt + MyAnimeList
    "gig_economy_intel": 0.70,           # Fiverr (real name!) + Contra + PeoplePerHour + Guru
    "coding_platform_intel": 0.85,       # LeetCode Next.js (real name + company!) + Codeforces API (real name + country!)
    "gravatar_full_intel": 0.95,         # Gravatar JSON: ALL linked accounts + real name + phone numbers!
    "email_account_discovery": 0.90,     # Gravatar links + Microsoft namespace + Spotify + GitHub email pivot
    "hibp_breach_intel": 0.92,           # HIBP breach list + XposedOrNot field names + EmailRep reputation
    "goodreads_intel": 0.50,           # Goodreads (real name!) + Wattpad (real name!) + LibraryThing
    "travel_nomad_intel": 0.45,        # Nomadlist (real name + location!) + iNaturalist + Couchsurfing
    "music_deep_intel": 0.65,          # SoundCloud oEmbed (real name keyless!) + Bandcamp + Mixcloud
    "knowledge_sharing_intel": 0.60,   # SlideShare (real name!) + ResearchGate + Academia.edu
    "niche_social_intel": 0.35,        # Ello + Minds + GETTR alternative social
    "ecommerce_seller_deep_intel": 0.55, # Etsy (real name!) + Poshmark + Depop seller profiles
    "portfolio_site_intel": 0.70,      # Behance (real name!) + Dribbble (real name!) + ArtStation
    "review_intel_deep": 0.55,         # Trustpilot (real name!) + G2 (real name!) + Capterra
    "speedrun_gaming_intel": 0.75,     # Speedrun.com API (real name + country + links!) + start.gg
    "crypto_web3_intel": 0.50,         # Mirror.xyz + Foundation.app + Zora real names
    "podcast_host_intel": 0.55,        # Podchaser (real name!) + Anchor + Buzzsprout
    "open_source_intel": 0.80,         # npm profile + crates.io API (real name!) + RubyGems + PyPI
    "volunteer_nonprofit_intel": 0.60, # Ko-fi (real name!) + OpenCollective + BMAC + Patreon
    "location_checkin_intel": 0.50,    # Foursquare (real name!) + AllTrails + komoot
    "gaming_esports_deep_intel": 0.60, # FACEIT (real name!) + ESL + Battlefy esports profiles
    "professional_learning_intel": 0.55, # Coursera instructor + edX + Pluralsight + Udemy profiles
    "dev_community_intel": 0.70,         # DEV.to (real name!) + Hashnode
    "art_design_intel": 0.65,            # ArtStation (real name!) + DeviantArt + 500px
    "sports_fitness_intel": 0.60,        # Strava (real name!) + Garmin Connect
    "language_learning_intel": 0.65,     # Duolingo JSON API (fullname + streak!) + Memrise
    "crowdfunding_intel": 0.55,          # Kickstarter (real name!) + Indiegogo + GoFundMe
    "photography_intel": 0.65,           # Flickr (real name!) + Unsplash + 500px
    "news_blogging_intel": 0.60,         # Substack (real name!) + Ghost + WordPress.com
    "book_reading_intel": 0.55,          # LibraryThing (real name!) + StoryGraph + BookWyrm
    "food_cooking_intel": 0.45,          # Cookpad + Allrecipes + Food52
    "dating_social_intel": 0.30,         # OkCupid + Zoosk (real name when exposed)
    "music_production_intel": 0.65,      # SoundCloud (real name!) + Bandcamp + ReverbNation + Audiomack
    "video_streaming_intel": 0.55,       # Rumble + Odysee + PeerTube (real name via API!)
    "academic_research_intel": 0.85,     # Google Scholar + Semantic Scholar + ORCID + OpenAlex: institution + citations!
    "finance_investing_intel": 0.50,     # Seeking Alpha + StockTwits API (real name!)
    "diy_maker_intel": 0.60,             # Instructables (real name!) + Thingiverse + Hackster + Hackaday
    "gaming_platform_intel": 0.60,       # Xbox gamertag + PSN + Twitch (real name!)
    "wellness_health_intel": 0.45,       # MyFitnessPal (real name!) + LoseIt + Cronometer
    "elearning_cert_intel": 0.65,        # Credly (real name!) + Codecademy + freeCodeCamp
    "regional_social_intel": 0.55,       # VK (real name!) + Weibo + Naver Blog
    "professional_network_intel": 0.65,  # Wellfound (real name!) + XING + Meetup
    "anime_manga_intel": 0.65,           # AniList GraphQL API + MyAnimeList (real name!)
    "startup_entrepreneur_intel": 0.60,  # Indie Hackers (real name!) + Product Hunt + BetaList
    "political_civic_intel": 0.30,       # Ballotpedia (public figures) + Change.org
    "sports_reference_intel": 0.45,      # FIDE chess ratings + Challengermode esports
    "lifestyle_fashion_intel": 0.50,     # Pinterest (real name!) + Lookbook + Chictopia
    "github_extended_intel": 0.80,       # GitHub itemprop name + commit email (high value!)
    "travel_booking_intel": 0.50,        # TripAdvisor (real name!) + Couchsurfing
    "volunteer_service_intel": 0.35,     # VolunteerMatch + Idealist nonprofit platform
    "genealogy_heritage_intel": 0.25,    # Geni.com + FindAGrave (real name records)
    "finance_intel": 0.75,              # Venmo (real name!) + CashApp + Robinhood + Coinbase Pay
    "art_creative_intel": 0.70,         # DeviantArt (real name!) + ArtStation + Redbubble + Society6
    "real_estate_intel": 0.65,          # Zillow agent (real name!) + Realtor.com + Redfin profiles
    "legal_public_intel": 0.80,         # FEC federal donation records (real name + employer!) + CourtListener PACER
    "education_email_intel": 0.65,      # Coursera, edX, Khan Academy, Duolingo, Udemy via email prefix
    "volunteering_intel": 0.60,         # Idealist (real name!), VolunteerMatch, All for Good, LinkedIn dir
    "local_community_intel": 0.55,      # Meetup (real name!), Eventbrite organizer, Luma host profile
    "professional_networking_intel": 0.75, # Wellfound (real name!), Crunchbase (name!), Xing (name!), Viadeo
    "cryptocurrency_intel": 0.60,       # Coinbase Pay (name!), Crypto.com, Binance Feed, Etherscan ENS
    "podcast_platforms_intel": 0.65,    # Spotify show, Apple Podcasts (name!), Anchor (name!), Podchaser
    "political_donation_intel": 0.90,   # FEC Schedule A (real name + employer + city + amount!) â€” very high signal!
    "job_posting_intel": 0.70,          # Himalayas (name!), Wellfound (name!), Indeed profile, LinkedIn jobs
    "discord_community_intel": 0.40,     # Disboard + Top.gg Discord communities
    "email_header_intel": 0.75,          # EmailRep.io (reputation + profiles!) + MXToolbox
    "username_variation_intel": 0.45,    # Namecheckr + Namechk multi-platform check
    "newsletter_intel": 0.55,            # Substack subdomain (real title!) + Beehiiv
    "domain_registration_intel": 0.60,   # ViewDNS reverse Whois + DomainBigData (domains owned!)
    "app_store_intel": 0.55,             # Google Play developer + App Store (real name!)
    "github_org_intel": 0.90,            # GitHub API (real name + email + company + location!)
    "npm_package_intel": 0.70,           # npm packages by author + PyPI search
    "twitter_advanced_intel": 0.75,      # X/Twitter og:title (real name!) + bio email
    "snapchat_intel": 0.55,              # Snapchat public profile (real name!)
    "pinterest_deep_intel2": 0.60,       # Pinterest og:title (real name!)
    # --- New 8 arms ---
    "india_identity_intel_new": 0.72,    # Naukri + Internshala + Shiksha + Workat.tech Indian professional profiles
    "pastebin_intel": 0.75,              # Pastebin + PSBDMP + Ghostbin + Dpaste paste site email mentions
    "social_proof_intel": 0.80,          # About.me + Linktree + Carrd + Campsite + bio.link real name + linked accounts
    # New modules: replit, huggingface, opensea/web3, peerlist, matrix/fediverse, wattpad, academic research, job history
    "job_history_intel": 0.85,          # LinkedIn og:title (name+title+company!) + Wellfound + Crunchbase
    # --- twitter_x_deep_intel.py arms ---
    "twitter_username_check": 0.65,
    "twitter_id_lookup": 0.60,
    "x_profile_deep": 0.60,
    "nitter_intel": 0.65,
    "twstalker_intel": 0.60,
    "tweetbeaver_intel": 0.55,
    "twitonomy_intel": 0.60,
    "socialblade_twitter": 0.65,
    "botometer_intel": 0.50,
    "tweepdiff_intel": 0.50,
    "truthsocial_intel": 0.60,
    "parler_intel": 0.60,
    "mastodon_intel": 0.60,
    "gab_intel": 0.60,
    "mewe_intel": 0.60,
    # --- instagram_tiktok_deep.py arms ---
    "instagram_web_intel": 0.65,
    "instagram_stories_intel": 0.65,
    "tiktok_web_intel": 0.65,
    "tiktok_bio_intel": 0.60,
    "snapchat_public_intel": 0.60,
    "vsco_intel": 0.55,
    "BeReal_intel": 0.55,
    "instagram_reel_intel": 0.60,
    "threads_intel": 0.60,
    "likee_intel": 0.55,
    "triller_intel": 0.55,
    "byte_intel": 0.55,
    "clubhouse_intel": 0.60,
    "twitter_spaces_intel": 0.55,
    "audiospace_intel": 0.50,
    # --- reddit_community_intel.py arms ---
    "reddit_user_deep": 0.65,
    "reddit_subreddit_intel": 0.60,
    "reddit_post_history": 0.60,
    "lemmy_instance_intel": 0.60,
    "kbin_intel": 0.55,
    "beehaw_intel": 0.55,
    "voat_intel": 0.45,
    "saidit_intel": 0.55,
    "ruqqus_intel": 0.45,
    "aether_intel": 0.45,
    "tildes_deep_intel": 0.60,
    "lobsters_deep_intel": 0.65,
    "hackernews_user_intel": 0.65,
    "barnacl_es_intel": 0.50,
    "dev_to_deep": 0.65,
    # Legacy arms (exist but not recently audited)
    "pwned_password": 0.70,
    "circadian": 0.60,
    "phone_meta": 0.65,
    "truecaller": 0.75,
    "chess_com": 0.65,
    "lichess": 0.65,
    "codeberg": 0.70,
    "steam": 0.65,
    "namemc": 0.65,
    "ransomware": 0.60,
    "crtsh": 0.80,
    "rdap": 0.75,
    "urlscan": 0.70,
    "internetdb": 0.65,
    "hackertarget": 0.70,
    "ahmia": 0.55,
    "naver": 0.45,
    "yandex_reverse": 0.50,
    "brave_dorks": 0.60,
    "searx": 0.55,
    "wikidata": 0.70,
    "wikipedia": 0.65,
    "companies_house": 0.75,
    "sec_fulltext": 0.70,
    "opensanctions": 0.65,
    "gleif": 0.65,
    "orcid": 0.75,
    "openalex": 0.70,
    "semantic_scholar": 0.75,
    "huggingface": 0.80,
    "gdelt": 0.55,
    "courtlistener": 0.65,
    # New social/breach/phone modules
    "news_media_intel": 0.60,
    "tech_community_intel": 0.65,
    "identity_verification_intel": 0.70,
    "document_sharing_intel": 0.60,
    "lifestyle_interest_intel": 0.55,
    "username_intelligence": 0.75,
    "dehashed_intel": 0.80,
    "intelx_intel": 0.75,
    "breachdirectory_intel": 0.80,
    "truecaller_intel_new": 0.75,
    "sync_me_intel": 0.75,
    "callerid_intel": 0.65,
    "pipl_intel": 0.75,
    "whitepages_phone_intel": 0.70,
    # --- New 8 professional identity arms ---
    "glassdoor_deep_intel": 0.70,       # Glassdoor personal profile og:title + Clearbit domain logo
    "crunchbase_person_intel": 0.75,    # Crunchbase person page (real name + bio!) + HackerNews Firebase API (email in bio!)
    "angellist_intel": 0.75,            # Wellfound (real name + job title + company!) + angel.co + F6S
    "naukri_deep_intel": 0.65,          # Naukri.com Indian professional profile + LinkedIn India directory
    "stackoverflow_deep_intel": 0.80,   # StackExchange API (name + reputation + location! keyless!) + cross-site check
    "producthunt_intel": 0.75,          # Product Hunt (real name + products made! + twitter + website!)
    "hashnode_intel": 0.75,             # Hashnode GraphQL API (real name + location! keyless!) + custom blog domain
    "dev_to_intel": 0.90,               # dev.to API (real name + location + twitter + github! fully keyless!)
    # --- New 10 social media deep intel arms ---
    "discord_deep_intel": 0.72,         # discord.id lookup: display name + snowflake creation date + server vanity
    "behance_intel": 0.75,              # Behance og:title: real name + job title from bio
    "substack_intel": 0.78,             # Substack publication API: author name + pub name keyless!
    "mastodon_intel": 0.70,             # 4 major instances + WebFinger: display name + bio + followers
    "flickr_intel": 0.68,               # Flickr og:title: real name + keyless nsid API
    "vk_intel": 0.80,                   # VK og:title: real name (Cyrillic + Latin) + location
    "telegram_channel_intel": 0.65,     # t.me preview + public posts: channel name + member count
    # --- New 8 platform arms ---
    "chess_gaming_intel": 0.75,         # Chess.com API (real name + country!) + Lichess open API (real name + bio!)
    "spotify_deep_intel": 0.65,         # Spotify open og:title (display name!) + public users API (keyless!)
    "steam_gaming_intel": 0.65,         # Steam community og:title (display name!) + profile location
    "strava_intel": 0.70,               # Strava og:title (real name!) + athlete search JSON (firstname + lastname + city!)
    "yelp_intel": 0.70,                 # Yelp user_details og:title (real name!) + location + review count
    "tripadvisor_intel": 0.68,          # TripAdvisor members og:title (real name!) + hometown + review count
    "mega_account_check": 0.80,         # 40-platform parallel account checker + og:title real name extraction
    # --- 3 high-priority breach/dark-web arms ---
    "darkweb_mention_intel": 0.80,      # Ahmia dark-web index + IntelX phonebook + DuckDuckGo pastebin dork
    "credential_exposure_intel": 0.85,  # LeakCheck.io + LeakCheck.net + Enzoic + Hudson Rock infostealer DB
    "paste_full_intel": 0.75,           # PSBDMP aggregator + Ghostbin + SearX pastebin dork + credential pattern check
    "url_proof_enricher": 0.70,         # Active HTTP check: confirms profile URLs for handles derived from email
    "email_to_profile_linker": 0.80,   # Derives handle candidates from email, confirms on 30+ platforms
    # --- dorking arms: Bing/DDG/Google/social dork engines ---
    "bing_dork_engine": 0.65,           # Bing HTML dorks: 5 patterns → LinkedIn/Instagram/GitHub/docs
    "duckduckgo_dork": 0.60,            # DDG HTML dorks: 4 patterns → email mentions + profile search
    "google_dork": 0.55,                # Google HTML dorks: 3 patterns (rate-limited) → email/LinkedIn/personal
    "social_dork_deep": 0.65,           # Nitter + Reddit + GitHub + Pastebin platform search
    "dorks_aggregator": 0.70,           # Multi-engine (Bing+DDG) × 5 patterns, deduplicated
    # gaming platforms deep
    "faceit_intel": 0.55, "speedrun_com_intel": 0.50,
    "itch_io_intel": 0.55, "backloggd_intel": 0.45,
    "psnprofiles_intel": 0.55, "retroachievements_intel": 0.50,
    "myanimelist_intel": 0.55, "letterboxd_intel": 0.55,
    "trakt_tv_intel": 0.50, "goodreads_intel": 0.55,
    "producthunt_intel": 0.60, "indiehackers_intel": 0.60,
    "wellfound_intel": 0.55,
    # creative platforms
    "vsco_intel": 0.55, "deviantart_intel": 0.55,
    "artstation_intel": 0.60, "behance_intel": 0.60,
    "dribbble_intel": 0.60, "redbubble_intel": 0.45,
    "patreon_intel": 0.55, "ko_fi_intel": 0.50,
    "gumroad_intel": 0.50, "soundcloud_deep_intel": 0.60,
    "bandlab_intel": 0.45, "musescore_intel": 0.45,
    "substack_intel": 0.65, "ghost_blog_intel": 0.50,
    "linktree_intel": 0.70, "carrd_intel": 0.50,
    # --- New gaming platform arms ---
    "riot_games": 0.60, "battle_net": 0.55, "epic_games": 0.55,
    "ubisoft_connect": 0.50, "gog_galaxy": 0.50, "itch_io_deep": 0.55,
    "faceit_deep": 0.55, "chess_deep": 0.60, "speedrun_com": 0.55,
    "gamertag_lookup": 0.55,
    # --- New fitness / health arms ---
    "strava_athlete": 0.60, "garmin_connect": 0.50, "mapmyrun": 0.50,
    "alltrails": 0.55, "polarsteps": 0.50, "wikiloc": 0.45,
    "couchsurfing": 0.50,
    # --- New entertainment tracking arms ---
    "goodreads": 0.50, "letterboxd": 0.55, "trakt_tv": 0.50,
    "simkl": 0.45, "myanimelist": 0.55, "tripadvisor_profile": 0.50,
    # --- New developer registry arms ---
    "cargo_crates": 0.65, "nuget_profile": 0.55, "rubygems": 0.60,
    "hex_pm": 0.60, "packagist": 0.50,
    # --- New social platform arms ---
    "producthunt": 0.65, "indiehackers": 0.60, "angel_co": 0.65,
    "wellfound": 0.65, "mastodon_social": 0.55, "bluesky_deep_v2": 0.60,
    "threads_deep": 0.60, "bereal_profile": 0.45, "vsco": 0.50,
    "tumblr_deep": 0.55, "deviantart_deep": 0.55, "artstation_deep": 0.60,
    # --- New creator economy arms ---
    "behance_deep": 0.60, "dribbble_deep": 0.60, "fiverr_deep": 0.55,
    "upwork_deep": 0.55, "etsy_shop": 0.55, "redbubble": 0.50,
    "patreon_deep": 0.55, "ko_fi": 0.50, "buymeacoffee": 0.50,
    "gumroad": 0.50, "substack_deep": 0.60, "ghost_blog": 0.50,
    # --- New music platform arms ---
    "soundcloud_deep": 0.60, "audiomack": 0.50, "jamendo": 0.45,
    "musescore": 0.45, "bandlab": 0.45,
    # --- New crypto / NFT arms ---
    "etherscan_ens": 0.55, "opensea": 0.55, "rarible": 0.50,
    # --- New regional / fediverse arms ---
    "vk_deep": 0.60, "rumble_deep": 0.50, "odysee_deep": 0.50,
    "kick_deep": 0.50, "minds_deep": 0.45, "mewe_deep": 0.45,
    "diaspora_deep": 0.40, "pixelfed_deep": 0.45, "peertube_deep": 0.40,
    "lemmy_deep": 0.45, "kbin_deep": 0.40,
    # --- New dating platform arms ---
    "okcupid_deep": 0.45, "zoosk_deep": 0.40, "plenty_of_fish": 0.40,
    "match_deep": 0.40,
    # --- New food / lifestyle arms ---
    "yelp_deep": 0.50, "untappd_deep": 0.50, "vivino_deep": 0.45,
    "ratebeer_deep": 0.45, "strava_club": 0.45,
    # --- New professional platform arms ---
    "xing_profile": 0.60, "researchgate_deep": 0.65, "academia_edu": 0.60,
    "speakerdeck_deep": 0.60, "sessionize_deep": 0.55, "slideshare_deep": 0.55,
    "about_me_deep": 0.55, "gravatar_profile": 0.70,
    # --- New 70-arm batch: developer registries, education, crypto, art, professional,
    #     gaming trackers, music audio, local places, misc link platforms ---
    # Developer package registries
    "crates_io_deep": 0.70,    # crates.io JSON API: Rust author login + name (keyless!)
    "nuget_gallery": 0.60,     # NuGet og:title: .NET package author display name
    "rubygems_deep": 0.65,     # RubyGems profile og:title: Ruby gem author name
    "hex_packages": 0.70,      # Hex.pm JSON API: Elixir author username + email (keyless!)
    "maven_central": 0.55,     # Maven Central search: Java package count by artifactId
    "conda_forge": 0.60,       # Anaconda.org og:title: Python data science author name
    "pub_dev": 0.55,           # pub.dev publisher page: Dart/Flutter package author
    # Education platforms
    "coursera_profile": 0.60,  # Coursera og:title: learner/instructor real name
    "edx_profile": 0.55,       # edX og:title: learner name (requires public profile)
    "udemy_profile": 0.65,     # Udemy og:title: instructor real name + course count
    "khan_academy": 0.55,      # Khan Academy og:title: student name + badges
    "duolingo_profile": 0.70,  # Duolingo JSON API: username + display name + XP (keyless!)
    "codecademy_profile": 0.55,# Codecademy og:title: learner/pro subscriber name
    "codewars_profile": 0.70,  # Codewars JSON API: username + real name + honor (keyless!)
    "exercism_profile": 0.60,  # Exercism og:title: learner/mentor profile name
    "brilliant_org": 0.60,     # Brilliant.org og:title: STEM learner name
    "pluralsight_profile": 0.60, # Pluralsight og:title: tech skills author/learner
    # Crypto / blockchain social
    "opensea_profile": 0.60,   # OpenSea og:title: NFT collector/artist display name
    "rarible_user": 0.55,      # Rarible og:title: NFT artist/collector display name
    "foundation_app": 0.60,    # Foundation.app og:title: NFT artist display name
    "zora_profile": 0.55,      # Zora og:title: NFT creator display name
    "lens_protocol": 0.60,     # Lens/Hey.xyz og:title: decentralized social name
    "farcaster_profile": 0.60, # Farcaster/Warpcast og:title: Web3 social display name
    "coinmarketcap_user": 0.55,# CMC community og:title: crypto enthusiast name
    "etherscan_ens_deep": 0.65, # ENS .eth resolve: Ethereum address + Twitter/GitHub links
    # Art / creative platforms
    "artfol_profile": 0.55,    # Artfol og:title: artist portfolio name
    "cara_app": 0.60,          # Cara.app og:title: anti-AI artist platform name
    "newgrounds_user": 0.60,   # Newgrounds og:title: animation/art/game creator name
    "inkblot_art": 0.50,       # Inkblot.art og:title: art sharing platform name
    "redbubble_deep": 0.60,    # Redbubble og:title: print-on-demand artist/shop name
    "society6_shop": 0.55,     # Society6 og:title: artist marketplace shop name
    "zazzle_shop": 0.50,       # Zazzle og:title: custom product designer name
    "spreadshirt": 0.50,       # Spreadshirt og:title: custom apparel store name
    # Professional network deep
    "toptal_profile": 0.65,    # Toptal og:title: elite freelancer real name + skills
    "hired_profile": 0.55,     # Hired.com 200/404: tech job marketplace candidate
    "contra_profile": 0.60,    # Contra og:title: commission-free freelancer name
    "malt_profile": 0.60,      # Malt og:title: European freelance marketplace name
    "coroflot_profile": 0.60,  # Coroflot og:title: design portfolio network name
    "designhill_designer": 0.55, # Designhill og:title: graphic design marketplace name
    # Gaming tracker platforms
    "ign_user": 0.45,          # IGN og:title: gaming media user profile
    "gamespot_user": 0.45,     # GameSpot og:title: gaming media user profile
    "destructoid_user": 0.40,  # Destructoid member page: gaming blog community
    "backloggd": 0.55,         # Backloggd og:title: game collection tracker name
    "howlongtobeat": 0.55,     # HowLongToBeat og:title: game completion tracker real name
    "giantbomb_user": 0.45,    # Giant Bomb og:title: gaming wiki community name
    "raptr_profile": 0.40,     # Raptr legacy profile: gaming social network
    "exophase": 0.60,          # Exophase og:title: multi-platform achievement real name
    "psn_profiles_deep": 0.65, # PSNProfiles og:title: PlayStation trophy tracker real name
    "truetrophies": 0.60,      # TrueTrophies og:title: Xbox community real name
    "trueachievements": 0.65,  # TrueAchievements og:title: Xbox achievement real name
    "retroachievements": 0.60, # RetroAchievements JSON API: retro gaming username + points
    # Music / audio deep
    "setlist_fm": 0.55,        # Setlist.fm user profile: concert tracker name
    "discogs_profile": 0.65,   # Discogs og:title: music marketplace collector/seller name
    "rateyourmusic": 0.55,     # RateYourMusic og:title: music review profile name
    "musicbrainz_user": 0.60,  # MusicBrainz og:title: open music database editor name
    "allmusic_artist": 0.55,   # AllMusic og:title: music database artist entry
    "genius_user": 0.60,       # Genius og:title: lyrics/annotation user/artist name
    # Local places / community
    "yelp_user": 0.55,         # Yelp user_details og:title: local reviewer real name
    "foursquare_user": 0.55,   # Foursquare og:title: location check-in profile name
    "zomato_user": 0.55,       # Zomato og:title: food review profile name
    "tripadvisor_member": 0.60,# TripAdvisor members og:title: travel reviewer real name
    "airbnb_user": 0.60,       # Airbnb users/show og:title: host/guest profile name
    # Misc link / bio page platforms
    "about_me_profile": 0.70,  # About.me og:title: personal landing page real name + bio
    "linktree_deep": 0.75,     # Linktree og:title + embedded links: ALL platform handles!
    "taplink": 0.60,           # Taplink og:title: mobile link-in-bio creator name
    "carrd_site": 0.65,        # Carrd subdomain og:title: personal site builder name
    "notion_public": 0.55,     # Notion @handle og:title: public workspace/profile name
    "bio_link": 0.65,          # Bio.link og:title: creator link page name
    "beacons_ai": 0.65,        # Beacons.ai og:title: creator link-in-bio name
    "milkshake_app": 0.55,     # Milkshake og:title: mobile creator site name
    # developer registry arms
    "crates_io_deep": 0.55, "hex_pm_intel": 0.50,
    "nuget_intel": 0.55, "rubygems_intel": 0.55,
    "codewars_intel": 0.60, "exercism_intel": 0.50,
    "duolingo_intel": 0.55, "coursera_intel": 0.50,
    "kaggle_intel": 0.60, "stackoverflow_teams_intel": 0.60,
    # fitness and sports arms
    "strava_deep": 0.60, "alltrails_intel": 0.50,
    "mapmyrun_intel": 0.45, "komoot_intel": 0.45,
    "cycling_analytics_intel": 0.40, "runkeeper_intel": 0.45,
    "chess_deep_lookup": 0.65, "fide_chess_intel": 0.50,
    # travel arms
    "tripadvisor_intel": 0.50, "couchsurfing_intel": 0.45,
    "nomadlist_intel": 0.55, "polarsteps_intel": 0.45,
    "inatgo_intel": 0.50, "travelblog_intel": 0.40,
    # regional social arms
    "vk_intel": 0.55, "ok_ru_intel": 0.45,
    "weibo_intel": 0.45, "xing_intel": 0.60,
    "taringa_intel": 0.40, "mix_intel": 0.40,
    "flipboard_intel": 0.45, "diaspora_intel": 0.40,
    # writing and publishing arms
    "medium_deep_intel": 0.65, "wattpad_intel": 0.55,
    "fanfiction_net_intel": 0.50, "ao3_intel": 0.50,
    "scribblehub_intel": 0.45, "royal_road_intel": 0.45,
    "goodreads_deep_intel": 0.60, "librarything_intel": 0.50,
    "bookwyrm_intel": 0.40,
    # tech community arms
    "lobsters_intel": 0.60, "tildes_intel": 0.50,
    "fosstodon_intel": 0.55, "codenewbie_intel": 0.50,
    "showwcase_intel": 0.55, "daily_dev_intel": 0.55,
    "hashnode_deep_intel": 0.60, "codenewbie_podcast_intel": 0.55,
    "sourceforge_intel": 0.55,
    # photography and visual arms
    "five_hundred_px_intel": 0.65, "flickr_deep_intel": 0.65,
    "unsplash_intel": 0.60, "pixabay_intel": 0.50,
    "pexels_intel": 0.50, "viewbug_intel": 0.45,
    "smugmug_intel": 0.50, "imgur_deep_intel": 0.55,
    # food and lifestyle arms
    "allrecipes_intel": 0.45, "food_com_intel": 0.45,
    "tastebook_intel": 0.45, "myfitnesspal_intel": 0.55,
    "cronometer_intel": 0.45, "vivino_intel": 0.50,
    "untappd_intel": 0.55,
    # crypto identity arms
    "mirror_xyz_intel": 0.50, "farcaster_deep_intel": 0.60,
    "lens_protocol_intel": 0.50, "etherscan_profile_intel": 0.55,
    "coingecko_intel": 0.45, "opensea_deep_intel": 0.55,
    "gitcoin_intel": 0.50,
    # academic and research arms
    "academia_edu_intel": 0.60, "researchgate_intel": 0.65,
    "mendeley_intel": 0.55, "semantic_scholar_deep": 0.60,
    "arxiv_author_intel": 0.60, "pubmed_author_intel": 0.55,
    "ieee_xplore_intel": 0.55,
    # music platform deep arms
    "lastfm_deep": 0.70, "spotify_profile_intel": 0.65,
    "bandcamp_intel": 0.60, "audiomack_intel": 0.55,
    "reverbnation_intel": 0.50, "mixcloud_intel": 0.60,
    "jamendo_intel": 0.45, "genius_deep_intel": 0.55,
    # volunteer and nonprofit arms
    "github_sponsors_intel": 0.60, "open_collective_intel": 0.55,
    "change_org_intel": 0.50, "crowdfunding_intel": 0.55,
    "indiegogo_intel": 0.50, "volunteermatch_intel": 0.45,
    # forum and community arms
    "reddit_deep_intel": 0.80, "quora_deep_intel": 0.65,
    "stackexchange_intel": 0.70, "stackexchange_meta_intel": 0.60,
    "wikipedia_editor_intel": 0.65, "discourse_meta_intel": 0.55,
    "lemmy_intel": 0.55, "hackernews_deep_intel": 0.70,
    # paste site arms
    "psbdmp_intel": 0.55, "pastebin_public_intel": 0.60,
    "ghostbin_intel": 0.45, "rentry_intel": 0.45,
    "github_gist_intel": 0.65, "hastebin_intel": 0.35,
    # --- dating social intel arms (dating_social_intel.py) ---
    "okcupid_social_intel": 0.45, "pof_social_intel": 0.40,
    "hinge_social_intel": 0.38, "coffee_meets_bagel_intel": 0.38,
    "zoosk_social_intel": 0.40, "bumble_social_intel": 0.38,
    "eharmony_social_intel": 0.40, "match_social_intel": 0.42,
    "badoo_social_intel": 0.40, "her_social_intel": 0.38,
    # --- pets & animals intel arms (pets_animals_intel.py) ---
    "rover_intel": 0.45, "petfinder_intel": 0.42,
    "thecatsite_intel": 0.38, "bringfido_intel": 0.37,
    "dogforum_intel": 0.37, "akc_intel": 0.42,
    "petcoach_intel": 0.40, "petmd_intel": 0.42,
    # --- parenting & family intel arms (parenting_family_intel.py) ---
    "babycenter_intel": 0.42, "whattoexpect_intel": 0.40,
    "thebump_intel": 0.40, "netmums_intel": 0.38,
    "mumsnet_intel": 0.42, "cafemom_intel": 0.40,
    "mothering_intel": 0.38, "babble_intel": 0.38,
    # --- language learning intel arms (language_learning_intel.py) ---
    "duolingo_social_intel": 0.50, "hellotalk_intel": 0.42,
    "tandem_intel": 0.42, "italki_intel": 0.45,
    "clozemaster_intel": 0.40, "busuu_intel": 0.40,
    "lingq_intel": 0.40, "memrise_intel": 0.40,
    "duolingo_intel": 0.75, "anki_shared_intel": 0.65,
    "pons_intel": 0.50, "hello_talk_intel": 0.50, "preply_intel": 0.55,
    # wellness_mindfulness_intel.py
    "headspace_intel": 0.55, "calm_intel": 0.55,
    "insight_timer_intel": 0.60, "habitica_intel": 0.65,
    "streaks_intel": 0.50, "bereal_intel": 0.60,
    "notion_intel": 0.65, "obsidian_publish_intel": 0.60,
    "roam_research_intel": 0.55, "logseq_intel": 0.55,
    "goodreads_intel": 0.70, "librarything_intel": 0.65,
    "bookshop_intel": 0.55, "storygraph_intel": 0.60,
    # security and hacker community arms
    "hackerone_intel": 0.65, "bugcrowd_intel": 0.60,
    "intigriti_intel": 0.55, "ctftime_intel": 0.60,
    "vulnhub_intel": 0.50, "exploit_db_intel": 0.55,
    "securitytrails_intel": 0.50, "shodan_intel": 0.55,
    # streaming and entertainment arms
    "youtube_deep_intel": 0.80, "twitch_deep_intel": 0.75,
    "tiktok_deep_intel": 0.75, "kick_intel": 0.60,
    "rumble_intel": 0.50, "odysee_intel": 0.50,
    "dailymotion_intel": 0.55, "vimeo_deep_intel": 0.65,
    # --- New job board arms ---
    "indeed_profile": 0.60,         # Indeed: resume profiles reveal real name + headline
    "ziprecruiter_profile": 0.55,   # ZipRecruiter: candidate profile pages
    "careerbuilder_profile": 0.55,  # CareerBuilder: job seeker resume profiles
    "monster_profile": 0.55,        # Monster.com: public job seeker profiles
    "dice_profile": 0.60,           # Dice.com: tech professional member profiles
    "simplyhired_profile": 0.50,    # SimplyHired: company/employer profile pages
    "lemon_io_profile": 0.65,       # Lemon.io: developer marketplace profiles (name + skills!)
    "braintrust_profile": 0.60,     # Braintrust: web3 talent network profiles
    "gun_io_profile": 0.60,         # Gun.io: vetted developer marketplace profiles
    "remoteok_profile": 0.55,       # Remote OK: remote job board user profiles
    "weworkremotely_profile": 0.50, # We Work Remotely: remote job board author profiles
    "flexjobs_profile": 0.50,       # FlexJobs: flexible job board profiles
    "powertofly_profile": 0.55,     # PowerToFly: diversity job platform profiles
    "authentic_jobs_profile": 0.50, # Authentic Jobs: design/dev job board profiles
    "jooble_profile": 0.45,         # Jooble: global job search aggregator employer profiles
    # --- New freelance platform arms ---
    "freelancer_com_profile": 0.65, # Freelancer.com: world's largest freelance marketplace
    "designcrowd_profile": 0.60,    # DesignCrowd: design contest platform profiles
    "themeforest_profile": 0.65,    # ThemeForest: Envato theme marketplace author profiles
    "creativemarket_profile": 0.65, # Creative Market: design asset shop owner profiles
    "microverse_profile": 0.60,     # Microverse: developer school public portfolios
    "workingnotworking_profile": 0.65, # Working Not Working: elite creative freelancer profiles
    "codecanyon_profile": 0.60,     # CodeCanyon: Envato code marketplace developer profiles
    "graphicriver_profile": 0.60,   # GraphicRiver: Envato design marketplace profiles
    "envato_elements_profile": 0.55, # Envato Elements: subscription asset platform profiles
    "solidgigs_profile": 0.50,      # SolidGigs: curated freelance leads profiles
    "truelancer_profile": 0.60,     # Truelancer: global freelance marketplace profiles
    "hirable_profile": 0.55,        # Hirable: developer career platform profiles
    # milestone messaging + social arms
    "pinterest_deep_intel": 0.75, "snapchat_intel": 0.65,
    "telegram_deep": 0.65, "discord_profile_intel": 0.60,
    "whatsapp_business_intel": 0.50, "line_intel": 0.45,
    # government and public records arms
    "opensanctions_intel": 0.65, "ofac_sdn_intel": 0.55,
    "uk_companies_house_intel": 0.60, "indian_mca_intel": 0.55,
    "eu_vat_intel": 0.60, "fec_donor_intel": 0.60,
    # app store and developer arms
    "google_play_intel": 0.60, "apple_developer_intel": 0.65,
    "f_droid_intel": 0.50, "chrome_webstore_intel": 0.55,
    "firefox_addons_intel": 0.60, "npm_deep_intel": 0.65,
    "pypi_intel": 0.65,
    # domain analysis arms
    "crtsh_intel": 0.65, "shodan_host_intel": 0.60,
    "virustotal_domain_intel": 0.60, "urlscan_intel": 0.65,
    "bgpview_intel": 0.55, "who_is_intel": 0.70,
    # social analytics and link-in-bio arms
    "linktree_intel": 0.80, "beacons_intel": 0.65,
    "later_media_intel": 0.60, "campsite_intel": 0.60,
    "bio_link_intel": 0.60, "allmylinks_intel": 0.60,
    "carrd_intel": 0.65, "about_me_intel": 0.70,
    "gravatar_intel": 0.75, "keybase_intel": 0.65,
    # professional networks arms
    "speakerdeck_intel": 0.65, "slideshare_intel": 0.60,
    "sessionize_intel": 0.65, "lanyrd_intel": 0.50,
    "papercall_intel": 0.60, "crunchbase_intel": 0.70,
    "angel_list_intel": 0.65, "producthunt_intel": 0.65,
    "indiehackers_intel": 0.60, "makerlog_intel": 0.55,
    # URL shortener intel arms
    "bitly_intel": 0.50, "rebrandly_intel": 0.45,
    "shortio_intel": 0.45, "cutt_ly_intel": 0.45,
    "tinyurl_intel": 0.40,
    # data broker intel arms
    "pipl_intel": 0.65, "spokeo_intel": 0.60,
    "whitepages_intel": 0.60, "intelius_intel": 0.55,
    "peekyou_intel": 0.65, "radaris_intel": 0.60,
    "beenverified_intel": 0.60, "truepeoplesearch_intel": 0.60,
    # email deep intel arms
    "hunter_io_intel": 0.65, "emailrep_intel": 0.75,
    "snov_io_intel": 0.60, "mailboxvalidator_intel": 0.60,
    "gravatar_email_deep": 0.80, "fullcontact_intel": 0.70,
    # phone deep intel arms
    "numverify_intel": 0.65, "phoneinfoga_intel": 0.60,
    "twilio_carrier_intel": 0.65, "phonevalidator_intel": 0.60,
    "sync_me_intel": 0.60, "truecaller_intel": 0.65,
    # image search intel arms
    "google_images_intel": 0.55, "tineye_intel": 0.60,
    "yandex_images_intel": 0.65, "bing_images_intel": 0.50,
    "google_lens_intel": 0.60, "pimeyes_intel": 0.65,
    # network privacy intel arms
    "ipapi_intel": 0.70, "proxycheck_intel": 0.70,
    "tor_exit_intel": 0.75, "cloudflare_radar_intel": 0.65,
    "greynoise_intel": 0.70, "ipwhois_intel": 0.65,
    # gaming identity intel arms
    "steamspy_intel": 0.55, "faceit_intel": 0.65,
    "esea_intel": 0.60, "op_gg_intel": 0.65,
    "tracker_gg_intel": 0.65, "aternos_intel": 0.50,
    "namemc_intel": 0.60,
    # startup and tech ecosystem arms
    "techcrunch_intel": 0.60, "ycombinator_intel": 0.70,
    "f6s_intel": 0.60, "startupschool_intel": 0.60,
    "founder_institute_intel": 0.60, "github_sponsors_deep_intel": 0.65,
    "devpost_intel": 0.60, "angel_co_startup_intel": 0.65,
    # dark web mention monitor arms
    "intelx_public_intel": 0.70, "psbdmp_deep_intel": 0.75,
    "leakix_deep_intel": 0.70, "dehashed_public_intel": 0.75,
    "raidforums_archive_intel": 0.65,
    "have_i_been_pwned_intel": 0.90, "xposedornot_intel": 0.85,
    # --- Sports analytics intel arms (sports_analytics_intel.py) ---
    "sports_analytics_intel": 0.60,  # Strava segments, VeloViewer, Zwift, TrainingPeaks, Lichess JSON real name
    # --- Maker / DIY community arms (maker_diy_intel.py) ---
    "maker_diy_intel": 0.55,         # Instructables, Thingiverse, Hackster, Hackaday, Arduino, SparkFun, PCBWay
    # --- Tabletop gaming arms (tabletop_gaming_intel.py) ---
    "tabletop_gaming_intel": 0.50,   # BoardGameGeek, TappedOut, Moxfield, CubeCobra, HearthPwn
    # --- Car / automotive arms (car_automotive_intel.py) ---
    "car_automotive_intel": 0.50,    # Bring a Trailer, Jalopnik author, Motor1 contributor, DriveTribe
    # --- journalism / news CMS arms (journalism_news_intel.py) ---
    "wordpress_author_intel": 0.55,  # WordPress.com read/feeds: blog og:title
    "blogger_profile_intel": 0.55,   # Blogger profile: real name from og:title
    "typepad_intel": 0.50,           # Typepad blog subdomain: blog og:title
    "tumblr_news_intel": 0.55,       # Tumblr deep: blog title og:title check
    "squarespace_intel": 0.50,       # Squarespace blog subdomain: site og:title
    "weebly_intel": 0.50,            # Weebly site subdomain: og:title
    "wix_intel": 0.50,               # Wix site subdomain: og:title
    "wordpress_org_intel": 0.60,     # WordPress.org contributor: real name + gravatar
    "drupal_org_intel": 0.60,        # Drupal.org contributor: real name
    "joomla_ext_intel": 0.55,        # Joomla Extensions: contributor display name
    # --- podcast platform additions (podcast_platforms_intel.py) ---
    "listennotes_intel": 0.60,       # Listen Notes podcast profile: show og:title
    "podbean_intel": 0.55,           # Podbean show subdomain: podcast og:title
    "buzzsprout_intel": 0.55,        # Buzzsprout show page: podcast og:title
    "transistor_fm_intel": 0.55,     # Transistor.fm show subdomain: podcast og:title
    "simplecast_intel": 0.55,        # Simplecast show subdomain: podcast og:title
    "podomatic_intel": 0.50,         # Podomatic show page: podcast og:title
    # --- newsletter platform additions (newsletter_intel.py) ---
    "ghost_newsletter_intel": 0.55,  # Ghost .ghost.io: newsletter og:title
    "revue_newsletter_intel": 0.50,  # Revue (Twitter): newsletter profile og:title
    "beehiiv_at_intel": 0.55,        # beehiiv @handle profile: newsletter og:title
    "convertkit_creator_intel": 0.55, # ConvertKit creator profile: og:title
    "mailchimp_archive_intel": 0.50, # Mailchimp archive: newsletter og:title
    "constantcontact_intel": 0.45,   # Constant Contact page: og:title
    # --- media / press arms (media_press_intel.py) ---
    "medium_pub_intel": 0.60,        # Medium publication/author: og:title real name
    "muck_rack_intel": 0.70,         # Muck Rack journalist: real name + beat (high value!)
    "journalism_co_uk_intel": 0.55,  # Journalism.co.uk author: real name
    "columbia_jr_intel": 0.55,       # Columbia Journalism Review author: real name
    "the_intercept_intel": 0.60,     # The Intercept staff: real name
    "vice_author_intel": 0.60,       # Vice author page: real name
    "buzzfeed_author_intel": 0.60,   # BuzzFeed author page: real name
    "vox_author_intel": 0.60,        # Vox author page: real name
    "verge_author_intel": 0.60,      # The Verge author page: real name
    "techcrunch_author_intel": 0.65, # TechCrunch author page: real name
    # --- fintech / crypto-exchange arms ---
    "cashapp_intel": 0.60,          # Cash App public $handle page
    "venmo_intel": 0.60,            # Venmo public profile
    "paypal_intel": 0.60,           # PayPal.me link
    "revolut_intel": 0.60,          # Revolut payment link
    "wise_intel": 0.60,             # Wise profile / invite link
    "robinhood_intel": 0.60,        # Robinhood profile
    "coinbase_intel": 0.60,         # Coinbase @handle profile
    "binance_intel": 0.60,          # Binance Feed profile
    "kraken_intel": 0.60,           # Kraken exchange profile
    "crypto_com_intel": 0.60,       # Crypto.com user profile
    "debank_intel": 0.65,           # DeBank DeFi portfolio + JSON API
    "zapper_intel": 0.60,           # Zapper DeFi portfolio
    "zerion_intel": 0.60,           # Zerion DeFi overview
    "gitcoin_profile_intel": 0.60,  # Gitcoin open-source funding profile
    "uniswap_intel": 0.65,          # Uniswap address + ENS resolve
    # --- e-commerce / marketplace arms ---
    "ebay_intel": 0.65,             # eBay seller with feedback count
    "amazon_seller_intel": 0.60,    # Amazon marketplace seller
    "etsy_intel": 0.65,             # Etsy shop / people profile
    "depop_intel": 0.60,            # Depop seller
    "poshmark_intel": 0.60,         # Poshmark closet
    "mercari_intel": 0.60,          # Mercari seller
    "vinted_intel": 0.60,           # Vinted member
    "grailed_intel": 0.60,          # Grailed menswear seller
    "stockx_intel": 0.60,           # StockX seller profile
    "gumtree_intel": 0.60,          # Gumtree seller
    "olx_intel": 0.60,              # OLX marketplace profile
    "flipkart_seller_intel": 0.60,  # Flipkart seller
    "shopee_intel": 0.60,           # Shopee seller
    "lazada_intel": 0.60,           # Lazada seller
    "craigslist_intel": 0.55,       # Craigslist username
    # --- payment / creator monetisation arms ---
    "patreon_intel": 0.65,          # Patreon creator og:title
    "buymeacoffee_intel": 0.60,     # Buy Me a Coffee creator
    "kofi_intel": 0.60,             # Ko-fi creator page
    "gofundme_intel": 0.60,         # GoFundMe campaign/organizer
    "streamlabs_intel": 0.60,       # Streamlabs tip page
    "throne_intel": 0.60,           # Throne wishlist
    "boosty_intel": 0.60,           # Boosty creator (Russian Patreon)
    "subscribestar_intel": 0.60,    # SubscribeStar creator
    "fanbox_intel": 0.60,           # Pixiv Fanbox creator
    "benevity_intel": 0.55,         # Benevity charity search
    # --- Home / interior design arms (home_design_intel.py) ---
    "houzz_intel": 0.65, "apartment_therapy_intel": 0.55,
    "room_intel": 0.55, "home_design_intel_base": 0.55,
    "pinterest_home_intel": 0.55, "roomsketcher_intel": 0.50,
    "homeaway_intel": 0.60, "airbnb_host_intel": 0.65,
    "couchsurfing_deep_intel": 0.60, "hipcamp_intel": 0.55,
    "hipflat_intel": 0.50, "fixya_intel": 0.50,
    "instructables_home_intel": 0.55, "bhg_circle_intel": 0.50,
    "dwell_intel": 0.50,
    # --- Health & wellness arms (health_wellness_intel.py) ---
    "strava_health_intel": 0.65,    # Strava fitness profile: real name + location
    "fitbit_intel": 0.55,           # Fitbit community profile
    "garmin_connect_intel": 0.60,   # Garmin Connect athlete profile
    "myfitnesspal_deep_intel": 0.65, # MyFitnessPal public food diary + profile
    "cronometer_deep_intel": 0.55,  # Cronometer food diary
    "noom_intel": 0.50,             # Noom wellness community
    "headspace_intel": 0.50,        # Headspace mindfulness community
    "calm_intel": 0.50,             # Calm meditation community
    "peloton_intel": 0.65,          # Peloton JSON API: real name + location
    "zwift_intel": 0.60,            # Zwift virtual cycling athlete
    "fitocracy_intel": 0.55,        # Fitocracy fitness community
    "dailymile_intel": 0.60,        # DailyMile running community: real name
    "sparkpeople_intel": 0.55,      # SparkPeople fitness/diet community
    # --- Medical professional arms (medical_professional_intel.py) ---
    "doximity_intel": 0.70,         # Doximity physician network: specialty + name
    "healthgrades_intel": 0.65,     # Healthgrades doctor profile
    "vitals_intel": 0.65,           # Vitals.com doctor profile
    "ratemds_intel": 0.60,          # RateMDs doctor review profile
    "practo_intel": 0.65,           # Practo India doctor directory
    "zocdoc_intel": 0.65,           # ZocDoc appointment booking
    "webmd_doctor_intel": 0.60,     # WebMD physician finder
    "pubmed_researcher_intel": 0.70, # PubMed author E-utils API (JSON)
    "orcid_deep_intel": 0.70,       # ORCID researcher JSON API + publication count
    "researchgate_deep_intel": 0.65, # ResearchGate profile + paper count
    "medical_professional_intel": 0.60, # Medical professional sweep
    # --- Mental health arms (mental_health_intel.py) ---
    "talkspace_intel": 0.65,        # Talkspace therapist directory
    "betterhelp_intel": 0.60,       # BetterHelp therapist directory
    "psychology_today_intel": 0.70, # Psychology Today therapist: real name + location
    "sevencups_intel": 0.55,        # 7 Cups peer support community
    "forums_mentalhealth_intel": 0.50, # MentalHealth.net forum member
    "mind_org_intel": 0.50,         # Mind.org UK community
    "reachout_intel": 0.55,         # ReachOut Australia community
    "nami_community_intel": 0.50,   # NAMI mental health community
    # --- Fashion & beauty arms (fashion_beauty_intel.py) ---
    "instagram_fashion_intel": 0.60, "pinterest_fashion_intel": 0.60,
    "polyvore_intel": 0.55, "lookbook_intel": 0.60,
    "chicisimo_intel": 0.60, "fashiolista_intel": 0.60,
    "stylewe_intel": 0.55, "depop_fashion_intel": 0.60,
    "vinted_fashion_intel": 0.60, "poshmark_fashion_intel": 0.60,
    "sephora_intel": 0.60, "beautylish_intel": 0.60,
    "influenster_intel": 0.60, "beautytalk_intel": 0.55,
    "covetfashion_intel": 0.55,
    # --- Home & interior design arms (home_design_intel.py) ---
    "houzz_intel": 0.60, "apartment_therapy_intel": 0.60,
    "room_intel": 0.55, "home_design_intel_base": 0.55,
    "pinterest_home_intel": 0.60, "roomsketcher_intel": 0.55,
    "homeaway_intel": 0.60, "airbnb_host_intel": 0.65,
    "couchsurfing_deep_intel": 0.60, "hipcamp_intel": 0.55,
    "hipflat_intel": 0.55, "fixya_intel": 0.55,
    "instructables_home_intel": 0.60, "bhg_circle_intel": 0.55,
    "dwell_intel": 0.60,
    # --- Arts & crafts arms (arts_crafts_intel.py) ---
    "ravelry_intel": 0.65, "craftsy_intel": 0.60,
    "etsy_maker_intel": 0.65, "spoonflower_intel": 0.60,
    "zazzle_intel": 0.60, "redbubble_maker_intel": 0.60,
    "society6_intel": 0.60, "deviantart_maker_intel": 0.60,
    "artsy_intel": 0.60, "artstation_maker_intel": 0.65,
    "behance_deep_maker_intel": 0.65, "dribbble_maker_intel": 0.65,
    "creativefabrica_intel": 0.60, "cricut_intel": 0.55,
    "silhouette_intel": 0.55,
    # --- breach_monitor_intel.py: 15 breach detection arms ---
    "dehashed_intel": 0.65,            # DeHashed result count scrape (email breaches)
    "leakcheck_intel": 0.70,           # LeakCheck.io keyless JSON API (breach count)
    "spycloud_intel": 0.65,            # SpyCloud enriched-stats breach count
    "hashes_org_intel": 0.60,          # Hashes.org account existence check
    "breachcompilation_intel": 0.65,   # BreachCompilation mention search
    "intelx_intel": 0.65,              # IntelX public search record count
    "leak_lookup_intel": 0.65,         # Leak-Lookup JSON API (breach sources)
    "weleakinfo_intel": 0.60,          # WeLeakInfo-style public endpoint
    "snusbase_intel": 0.65,            # Snusbase JSON search
    "hashibi_intel": 0.60,             # Hashibi breach lookup
    "breach_directory_intel": 0.65,    # BreachDirectory public API
    "ghostproject_intel": 0.65,        # GhostProject breach/paste API
    "h8mail_intel": 0.70,              # h8mail-style aggregated (XposedOrNot + EmailRep)
    "databreach_intel": 0.60,          # DataBreaches.net news mentions
    "leakix_intel": 0.65,              # LeakIX infrastructure leaks
    # --- threat_intel.py: 15 new threat intelligence arms ---
    "alienvault_otx_intel": 0.70,      # AlienVault OTX pulse count for email/domain
    "abuseipdb_intel": 0.70,           # AbuseIPDB abuse confidence score (IP)
    "phishtank_intel": 0.65,           # PhishTank domain phishing database check
    "google_safe_browsing_intel": 0.65, # Google Safe Browsing transparency report
    "virustotal_hash_intel": 0.65,     # VirusTotal domain detection count
    "threatcrowd_intel": 0.65,         # ThreatCrowd email/domain JSON threat intel
    "censys_intel": 0.65,              # Censys.io exposed hosts search
    "ipinfo_intel": 0.70,              # IPinfo.io JSON carrier + country (IP)
    "maxmind_intel": 0.60,             # MaxMind GeoIP demo check
    "ipqualityscore_intel": 0.65,      # IPQualityScore fraud/proxy/VPN score
    "fraud_labs_intel": 0.60,          # FraudLabs Pro IP fraud screening
    "apivoid_intel": 0.65,             # APIVoid IP reputation blacklist check
    "blocklist_de_intel": 0.70,        # Blocklist.de SSH/spam attack reports
    "spamhaus_intel": 0.70,            # Spamhaus ZEN DNSBL listing check
    "mxtoolbox_intel": 0.65,           # MXToolBox DNS blacklist check
    # --- travel_location_intel.py ---
    "tripadvisor_profile_intel": 0.60, "airbnb_host_intel": 0.65,
    "booking_intel": 0.60, "vrbo_intel": 0.60,
    "couchsurfing_intel": 0.65, "nomadlist_intel": 0.70,
    "tripit_intel": 0.60, "travello_intel": 0.55,
    "polarsteps_intel": 0.60, "komoot_intel": 0.65,
    "alltrails_intel": 0.65, "mapillary_intel": 0.65,
    "openstreetmap_intel": 0.65, "geocaching_intel": 0.60,
    # devtools_cloud_intel.py
    "vercel_intel": 0.65, "netlify_intel": 0.65, "heroku_intel": 0.60,
    "digitalocean_intel": 0.65, "cloudflare_community_intel": 0.65,
    "aws_community_intel": 0.60, "postman_intel": 0.65,
    "jsfiddle_intel": 0.65, "codesandbox_intel": 0.65,
    "stackblitz_intel": 0.60, "gitpod_intel": 0.60,
    "railway_intel": 0.60, "supabase_intel": 0.60,
    "planetscale_intel": 0.55,
    # photography_visual_intel.py
    "flickr_intel": 0.65, "pixabay_intel": 0.60,
    "unsplash_deep_intel": 0.70, "pexels_intel": 0.60,
    "shutterstock_intel": 0.60, "fivehundredpx_intel": 0.65,
    "viewbug_intel": 0.55, "smugmug_intel": 0.65,
    "behance_deep_intel": 0.70, "dribbble_deep_intel": 0.70,
    "artstation_deep_intel": 0.70, "deviantart_deep_intel": 0.65,
    "canva_intel": 0.60, "figma_intel": 0.65,
    # --- archive_web_intel.py: 15 web archive & corporate registry arms ---
    "wayback_machine_intel": 0.65,     # Wayback Machine CDX API: snapshot count + earliest/latest URL
    "wayback_snapshots_intel": 0.65,   # Wayback CDX: last 5 snapshots with timestamps
    "archive_today_intel": 0.60,       # Archive.today: cached page timestamp
    "cachedview_intel": 0.60,          # CachedView aggregator: Google + Wayback cache check
    "timetravel_mementos_intel": 0.60, # TimeTravel.mementoweb.org: multi-archive memento count
    "googlecache_intel": 0.60,         # Google Cache check via DDG instant answer
    "archive_org_account_intel": 0.65, # Archive.org account profile: uploads + collections
    "opencorporates_intel": 0.65,      # OpenCorporates JSON API: company registration data
    "northdata_intel": 0.60,           # NorthData: German company registry + officer names
    "corpwatch_intel": 0.60,           # CorpWatch: corporate accountability database
    "bbb_intel": 0.60,                 # Better Business Bureau: business profile + rating
    "yelp_biz_intel": 0.60,            # Yelp business profile: rating + category
    "google_my_business_intel": 0.60,  # Google Maps business profile via DDG
    "foursquare_venue_intel": 0.60,    # Foursquare venue search: check-ins + category
    "tripadvisor_biz_intel": 0.60,     # TripAdvisor business profile: rating + reviews
    # --- legal_compliance_intel.py ---
    "sec_edgar_intel": 0.65, "fcc_license_intel": 0.65,
    "patents_google_intel": 0.65, "justia_intel": 0.60,
    "courtlistener_intel": 0.65, "patents_epo_intel": 0.60,
    "trademark_intel": 0.65,
    # --- opsec_exposure_intel.py: 15 OPSEC / digital exposure arms ---
    "google_footprint_intel": 0.60,    # Google DDG dork: email mentions on public web
    "bing_footprint_intel": 0.60,      # Bing dork: email/handle footprint search
    "duckduckgo_footprint_intel": 0.60, # DDG dork: email/handle footprint
    "web_mentions_intel": 0.60,        # Mention aggregation: Google + Bing + DDG combined
    "pastebin_search_intel": 0.60,     # Pastebin + PSBDMP: leaked email mentions
    "scribd_intel": 0.60,              # Scribd: document uploads by username
    "slideshare_deep_intel": 0.60,     # SlideShare: presentation uploads by username
    "google_docs_intel": 0.60,         # Google Docs: public doc search via DDG
    "dropbox_intel": 0.60,             # Dropbox: public shared links via DDG
    "box_intel": 0.60,                 # Box: public shared content via DDG
    "onedrive_intel": 0.60,            # OneDrive: public shared links via DDG
    "gist_search_intel": 0.60,         # GitHub Gist: public gists with email/handle
    "codepen_intel": 0.60,             # CodePen: public pens by username
    "jsfiddle_intel": 0.60,            # JSFiddle: public fiddles by username
    "repl_it_intel": 0.60,             # Replit: public repls by username
    # --- google_workspace_intel.py: 15 Google ecosystem arms ---
    "google_plus_intel": 0.60,         # Google+ archive: profile data from Google APIs
    "google_scholar_intel": 0.65,      # Google Scholar: author profile + citation count
    "youtube_channel_intel": 0.60,     # YouTube channel: subscriber count + about
    "google_maps_intel": 0.60,         # Google Maps Local Guide: review count + profile
    "google_play_deep": 0.60,          # Google Play developer: app count + publisher name
    "gmail_check_intel": 0.60,         # Gmail existence: Gravatar + Google account probe
    "google_calendar_intel": 0.60,     # Google Calendar public calendar check
    "google_sites_intel": 0.60,        # Google Sites: public sites by user
    "blogger_intel": 0.60,             # Blogger: blog posts + profile by username
    "google_groups_intel": 0.60,       # Google Groups: group memberships + post history
    "picasa_intel": 0.60,              # Picasa/Google Photos: public albums
    "google_classroom_intel": 0.60,    # Google Classroom: public course listings
    "google_meet_intel": 0.60,         # Google Meet: scheduled public meetings check
    "google_drive_intel": 0.60,        # Google Drive: public shared files via DDG
    "google_myactivity_intel": 0.60,   # Google My Activity: public activity signals
    # --- music_streaming_intel.py: 15 new music platform arms ---
    "spotify_artist_intel": 0.60,      # Spotify open user profile og:title
    "apple_music_intel": 0.55,         # Apple Music artist search og:title
    "soundcloud_deep_intel": 0.65,     # SoundCloud og:title + follower count
    "bandcamp_deep_intel": 0.60,       # Bandcamp subdomain og:title + search
    "audiomack_deep_intel": 0.60,      # AudioMack JSON API + og:title
    "reverbnation_deep_intel": 0.60,   # ReverbNation og:title + genre + city
    "genius_artist_intel": 0.60,       # Genius artist page og:title
    "setlistfm_deep_intel": 0.55,      # Setlist.fm artist search + setlist count
    "discogs_deep_intel": 0.60,        # Discogs artist og:title + release count
    "rateyourmusic_intel": 0.55,       # RateYourMusic artist page og:title
    "last_fm_deep_intel": 0.60,        # Last.fm user og:title + scrobble count
    "soundclick_intel": 0.60,
    "genius_intel": 0.72, "musixmatch_intel": 0.68,
    "setlist_fm_intel": 0.70, "discogs_intel": 0.75,
    "soundtrap_intel": 0.68, "splice_intel": 0.70,
    "looperman_intel": 0.65, "gigsalad_music_intel": 0.68,
    "musicbrainz_intel": 0.65,         # MusicBrainz JSON API: artist name + country
    "allmusic_intel": 0.55,            # AllMusic artist page og:title
    "jamendo_deep_intel": 0.55,        # Jamendo artist page og:title + track count
    "mixcloud_deep_intel": 0.65,       # Mixcloud JSON API: mix count + follower count
    # --- education_mooc_intel.py: 15 education/MOOC arms ---
    "coursera_deep_intel": 0.60,       # Coursera learner/instructor og:title
    "edx_intel": 0.55,                 # edX learner profile og:title
    "udemy_intel": 0.65,               # Udemy instructor og:title + course count
    "khan_academy_intel": 0.55,        # Khan Academy learner og:title
    "codecademy_deep_intel": 0.55,     # Codecademy learner og:title
    "pluralsight_intel": 0.60,         # Pluralsight author og:title
    "linkedin_learning_intel": 0.60,   # LinkedIn Learning instructor og:title
    "skillshare_intel": 0.55,          # Skillshare teacher og:title + class count
    "teachable_deep_intel": 0.55,      # Teachable instructor og:title
    "udacity_intel": 0.50,             # Udacity course og:title
    "brilliant_intel": 0.55,           # Brilliant.org profile og:title
    "datacamp_intel": 0.60,            # DataCamp learner og:title
    "leetcode_deep_intel": 0.65,       # LeetCode profile + contest rating extraction
    "hackerrank_deep_intel": 0.60,     # HackerRank og:title + badge count
    "codeforces_deep_intel": 0.65,     # Codeforces JSON API: rating + rank + country
    # --- influencer_analytics_intel.py: 15 influencer analytics arms ---
    "socialblade_intel": 0.55,
    "socialblade_twitter_intel": 0.55,
    "socialblade_instagram_intel": 0.55,
    "socialblade_tiktok_intel": 0.55,
    "hypeauditor_intel": 0.55,
    "not_just_analytics_intel": 0.45,
    "influencermarketinghub_intel": 0.45,
    "klear_intel": 0.45,
    "traackr_intel": 0.40,
    "modash_intel": 0.45,
    "phlanx_intel": 0.45,
    "followerwonk_intel": 0.50,
    "tweetreach_intel": 0.45,
    "mention_intel": 0.45,
    "brand24_intel": 0.45,
    # --- content_creator_intel.py: 13 new content creator arms ---
    "stan_store_intel": 0.55,
    "fourthwall_intel": 0.55,
    "whop_intel": 0.50,
    "circle_so_intel": 0.50,
    "kajabi_intel": 0.55,
    "teachable_intel": 0.55,
    "thinkific_intel": 0.55,
    "podia_intel": 0.50,
    "mighty_networks_intel": 0.50,
    "discourse_intel": 0.55,
    "substack_deep_intel": 0.60,
    "ghost_deep_intel": 0.60,
    "beehiiv_deep_intel": 0.55,
    # --- sports_esports_intel.py: 15 sports and esports arms ---
    "mlb_intel": 0.55,
    "nfl_intel": 0.55,
    "nba_intel": 0.55,
    "espn_intel": 0.50,
    "sofascore_intel": 0.60,
    "whoscored_intel": 0.55,
    "transfermarkt_intel": 0.60,
    "sportsreference_intel": 0.55,
    "liquipedia_intel": 0.65,
    "vlr_gg_intel": 0.65,
    "hltv_intel": 0.65,
    "aoeelo_intel": 0.60,
    "chess_speed_intel": 0.65,
    "esportsearnings_intel": 0.60,
    "gamersrdy_intel": 0.50,
    # --- indian_platforms_intel.py: 15 India-specific platform arms ---
    "moj_intel": 0.60,          # Moj short video: og:title real name (India's TikTok)
    "josh_intel": 0.60,         # Josh short video: og:title real name
    "sharechat_intel": 0.60,    # ShareChat: og:title real name (Indian vernacular social)
    "koo_intel": 0.60,          # Koo microblog: og:title real name (Indian Twitter)
    "naukri_intel": 0.60,       # Naukri.com: og:title professional name
    "shine_intel": 0.60,        # Shine.com: og:title professional name
    "acres_99_intel": 0.60,     # 99Acres: og:title property agent/seller name
    "magicbricks_intel": 0.60,  # MagicBricks: og:title agent name
    "flipkart_profile_intel": 0.60, # Flipkart: og:title user display name
    "meesho_intel": 0.60,       # Meesho: og:title social commerce seller
    "snapdeal_intel": 0.60,     # Snapdeal: og:title seller name
    "zomato_profile_intel": 0.60, # Zomato: og:title food user profile
    "swiggy_intel": 0.60,       # Swiggy: og:title user profile
    "paytm_intel": 0.60,        # Paytm: og:title merchant/user profile
    "phonepe_intel": 0.60,      # PhonePe: og:title merchant profile
    # --- chinese_platforms_intel.py: 15 Chinese/Asian platform arms ---
    "weibo_deep_intel": 0.60,   # Weibo: og:title real name (Chinese Twitter)
    "wechat_intel": 0.60,       # WeChat public: Sogou search result name
    "bilibili_intel": 0.60,     # Bilibili: JSON API uname + uid (keyless)
    "douyin_intel": 0.60,       # Douyin: og:title real name (Chinese TikTok)
    "zhihu_intel": 0.60,        # Zhihu: og:title real name (Chinese Quora)
    "tiktok_global_intel": 0.60, # TikTok global: oEmbed author_name
    "xhs_intel": 0.60,          # Xiaohongshu (RED): og:title real name
    "kuaishou_intel": 0.60,     # Kuaishou: og:title real name
    "line_deep_intel": 0.60,    # LINE timeline: og:title real name
    "kakao_intel": 0.60,        # KakaoStory: og:title real name
    "naver_blog_intel": 0.60,   # Naver Blog: og:title real name
    "naver_cafe_intel": 0.60,   # Naver Cafe: og:title community name
    "cyworld_intel": 0.60,      # Cyworld: og:title Korean SNS name
    "twitter_jp_intel": 0.60,   # Twitter JP: oEmbed + JP char detection
    "mixi_intel": 0.60,         # Mixi: og:title Japanese SNS name
    # --- russian_platforms_intel.py: 15 Russian/Eastern European platform arms ---
    "vk_deep_intel": 0.60,      # VK: og:title real name + friends count
    "ok_ru_deep_intel": 0.60,   # Odnoklassniki: og:title real name
    "telegram_public_intel": 0.60, # Telegram public channel: title + subscriber count
    "yandex_map_intel": 0.60,   # Yandex Maps: og:title contributor name
    "habr_intel": 0.60,         # Habr.com: JSON API fullname + karma
    "pikabu_intel": 0.60,       # Pikabu.ru: og:title community user
    "livejournal_intel": 0.60,  # LiveJournal: og:title blog name
    "myspace_russia_intel": 0.60, # MySpace: og:title legacy profile
    "mail_ru_intel": 0.60,      # Mail.ru My World: og:title social name
    "zveronline_intel": 0.60,   # ZverOnline: og:title Russian classifieds
    "avito_intel": 0.60,        # Avito: og:title Russian classifieds seller
    "cian_intel": 0.60,         # CIAN: og:title real estate agent
    "hh_ru_intel": 0.60,        # HH.ru: og:title job profile
    "superjob_intel": 0.60,     # SuperJob: og:title job profile
    "linkedin_russia_intel": 0.60, # LinkedIn (CIS market): og:title + Cyrillic detection
    # --- academic_research_intel.py: 12 new academic/research arms ---
    "google_scholar_deep_intel": 0.65,  # Google Scholar: author profile + citation count + result count
    "semantic_scholar_deep_intel": 0.65, # Semantic Scholar JSON API: paper count + citations + h-index
    "ssrn_intel": 0.60,                  # SSRN social sciences: author publication page og:title
    "pubmed_intel": 0.60,                # PubMed NCBI: author search result count extraction
    "arxiv_intel": 0.60,                 # arXiv: author XML feed result count
    "orcid_deep_intel": 0.65,            # ORCID JSON API: researcher real name + publication count
    "figshare_intel": 0.60,              # Figshare JSON API: article count by user
    "zenodo_intel": 0.60,                # Zenodo JSON API: repository record hit count
    "loop_frontiers_intel": 0.60,        # Frontiers in Science Loop: researcher og:title
    "publons_intel": 0.60,               # Publons/Web of Science: reviewer profile og:title
    "impactstory_intel": 0.60,           # ImpactStory: academic impact metrics profile
    "dimensions_intel": 0.60,            # Dimensions.ai: publication result count extraction
    # --- podcast_audio_intel.py: 15 individual podcast platform arms ---
    "spotify_podcast_intel": 0.60,       # Spotify podcast show og:title
    "apple_podcasts_intel": 0.60,        # Apple Podcasts show og:title
    "google_podcasts_intel": 0.55,       # Google Podcasts search og:title
    "anchor_fm_intel": 0.60,             # Anchor.fm: podcast host real name + episode count
    "podchaser_intel": 0.65,             # Podchaser: podcast creator real name og:title
    "podbean_intel": 0.60,               # Podbean subdomain: podcast og:title
    "simplecast_intel": 0.60,            # Simplecast subdomain: podcast og:title
    "buzzsprout_intel": 0.60,            # Buzzsprout: podcast host og:title
    "transistorfm_intel": 0.60,          # Transistor.fm: podcast og:title
    "castos_intel": 0.55,                # Castos: podcast og:title
    "redcircle_intel": 0.60,             # RedCircle: podcast show og:title
    "player_fm_intel": 0.60,             # Player.fm: podcast + subscriber count
    "listen_notes_intel": 0.55,          # Listen Notes: podcast search result count
    "castbox_intel": 0.55,               # Castbox: podcast og:title
    "overcast_intel": 0.60,              # Overcast: podcast og:title
    # --- volunteering_charity_intel.py: 15 volunteering/charity arms ---
    "justgiving_intel": 0.60,            # JustGiving: fundraiser name + amount raised
    "crowdfunder_intel": 0.60,           # Crowdfunder UK: project og:title + amount
    "gofundme_intel": 0.60,              # GoFundMe: organizer og:title
    "kickstarter_deep_intel": 0.65,      # Kickstarter: creator real name + project count
    "indiegogo_intel": 0.60,             # Indiegogo: individual profile og:title
    "opencollective_intel": 0.65,        # Open Collective JSON API: collective name + contributors
    "donorbox_intel": 0.60,              # DonorBox: charity donation page og:title
    "fundrize_intel": 0.55,              # Funraise: charity og:title
    "charity_navigator_intel": 0.55,     # Charity Navigator: charity search result count
    "give_org_intel": 0.55,              # Give.org/BBB: charity review og:title
    "globalgiving_deep_intel": 0.55,     # GlobalGiving: project search result count
    "benevity_intel": 0.55,              # Benevity: corporate giving profile og:title
    "volunteer_world_intel": 0.60,       # Volunteer World: volunteer profile og:title
    "workaway_intel": 0.60,              # Workaway: volunteer travel profile og:title
    "worldpackers_intel": 0.60,          # Worldpackers: volunteer profile og:title
    # --- github_deep_intel.py: 15 arms ---
    "github_contributions_graph": 0.70,  # GitHub contribution count from profile HTML
    "github_orgs_intel": 0.75,           # GitHub JSON API: orgs (employer clues!)
    "github_starred_intel": 0.65,        # GitHub JSON API: starred repos (interests)
    "github_gists_intel": 0.65,          # GitHub JSON API: gist count + descriptions
    "gitlab_deep_intel": 0.75,           # GitLab JSON API: real name+bio+location
    "bitbucket_intel": 0.70,             # Bitbucket JSON API: display_name+location
    "sourcehut_intel": 0.60,             # SourceHut profile og:title
    "codeberg_intel": 0.70,              # Codeberg Gitea JSON API: real name+followers
    "gitea_intel": 0.65,                 # Gitea.com JSON API: real name+location
    "forgejo_intel": 0.60,               # Forgejo repos via Codeberg API
    "launchpad_intel": 0.70,             # Launchpad JSON API: karma+display_name
    "phabricator_intel": 0.60,           # Phabricator profile og:title
    "gitkraken_intel": 0.60,             # GitKraken profile og:title
    "azure_devops_intel": 0.65,          # Azure DevOps org og:title
    "jetbrains_space_intel": 0.60,       # JetBrains Space profile og:title
    # --- stackoverflow_deep2_intel.py: 15 arms ---
    "stackoverflow_deep2_intel": 0.75,   # Stack Overflow JSON: rep+badges+answers+location
    "stackexchange_meta_intel": 0.65,    # Meta Stack Exchange JSON: username presence
    "superuser_intel": 0.65,             # Super User JSON: username presence
    "serverfault_deep_intel": 0.65,      # Server Fault JSON: username presence
    "askubuntu_intel": 0.65,             # Ask Ubuntu JSON: username presence
    "security_stackexchange_intel": 0.65, # Security SE JSON: username presence
    "mathoverflow_intel": 0.65,          # MathOverflow JSON: username presence
    "devops_stackexchange_intel": 0.65,  # DevOps SE JSON: username presence
    "apple_stackexchange_intel": 0.60,   # Apple SE JSON: username presence
    "android_stackexchange_intel": 0.60, # Android SE JSON: username presence
    "gaming_stackexchange_intel": 0.60,  # Arqade JSON: username presence
    "travel_stackexchange_intel": 0.60,  # Travel SE JSON: username presence
    "cooking_stackexchange_intel": 0.60, # Cooking SE JSON: username presence
    "movies_stackexchange_intel": 0.60,  # Movies SE JSON: username presence
    "networkengineering_stackexchange_intel": 0.60, # Network Eng SE JSON: username presence
    # --- ansible_devops_intel.py: 15 arms ---
    "ansible_galaxy_intel": 0.70,        # Ansible Galaxy JSON: downloads+content count
    "terraform_registry_intel": 0.70,    # Terraform Registry JSON: provider count
    "docker_hub_deep_intel": 0.75,       # Docker Hub JSON: total repo count
    "pypi_deep_intel": 0.65,             # PyPI profile og:title + package count
    "rubygems_deep_intel": 0.65,         # RubyGems profile og:title + gem count
    "nuget_deep_intel": 0.65,            # NuGet profile og:title + package count
    "cargo_deep_intel": 0.65,            # crates.io JSON: total downloads
    "pub_dev_intel": 0.65,               # pub.dev publisher page + package count
    "maven_deep_intel": 0.70,            # Maven Central JSON: artifact count
    "gradle_intel": 0.60,                # Gradle plugins portal: plugin count
    "hackage_intel": 0.65,               # Hackage profile og:title + package count
    "cran_intel": 0.65,                  # CRAN check results: maintainer + package count
    "conda_forge_intel": 0.60,           # Conda-forge feedstock mention
    "homebrew_intel": 0.65,              # Homebrew formula JSON: description+version
    "openwrt_intel": 0.60,               # OpenWrt maintainer mention
    # --- crypto_blockchain_intel.py ---
    "etherscan_intel": 0.65,             # Etherscan: Ethereum tx count via JSON API
    "bscscan_intel": 0.65,              # BscScan: BNB Chain tx count via JSON API
    "polygonscan_intel": 0.65,          # PolygonScan: Polygon tx count via JSON API
    "debank_intel": 0.65,               # DeBank: DeFi portfolio balance via JSON API
    "zerion_intel": 0.65,               # Zerion: wallet portfolio via JSON API
    "opensea_intel": 0.70,              # OpenSea: NFT profile JSON API w/ username+bio+socials
    "nftgo_intel": 0.65,                # NFTGo: NFT count via JSON API
    "magic_eden_intel": 0.65,           # Magic Eden: Solana wallet activities via JSON API
    "solana_explorer_intel": 0.65,      # Solana: wallet balance via RPC JSON API
    "bitcoin_explorer_intel": 0.70,     # blockchain.info: Bitcoin tx count + balance
    "coinbase_profile_intel": 0.60,     # Coinbase: profile og:title
    "binance_profile_intel": 0.60,      # Binance: profile og:title
    "crypto_com_intel": 0.60,           # Crypto.com: profile og:title
    "kraken_intel": 0.60,               # Kraken: profile og:title
    "coingecko_portfolio_intel": 0.60,  # CoinGecko: portfolio og:title
    # --- stock_trading_intel.py ---
    "robinhood_intel": 0.60,            # Robinhood: profile og:title
    "etoro_intel": 0.70,                # eToro: trader JSON API w/ copiers + gain
    "tradingview_intel": 0.65,          # TradingView: profile og:title
    "stocktwits_intel": 0.70,           # StockTwits: JSON API w/ followers + watchlist
    "seeking_alpha_intel": 0.60,        # Seeking Alpha: contributor profile og:title
    "motley_fool_intel": 0.60,          # Motley Fool: author profile og:title
    "zacks_intel": 0.60,                # Zacks: research profile og:title
    "finviz_intel": 0.60,               # FinViz: portfolio user og:title
    "m1_finance_intel": 0.60,           # M1 Finance: profile og:title
    "wealthsimple_intel": 0.60,         # Wealthsimple: profile og:title
    "betterment_intel": 0.60,           # Betterment: profile og:title
    "fundrise_intel": 0.60,             # Fundrise: investor profile og:title
    "angel_investing_intel": 0.65,      # AngelList: investor profile og:title
    "carta_intel": 0.60,                # Carta: equity profile og:title
    "sharesies_intel": 0.60,            # Sharesies: investor profile og:title
    # --- job_career_intel.py ---
    "linkedin_deep_intel": 0.65,        # LinkedIn: og:title name + headline
    "glassdoor_intel_new": 0.65,        # Glassdoor: member profile og:title
    "indeed_intel": 0.65,               # Indeed: resume profile og:title
    "monster_intel": 0.60,              # Monster: profile og:title
    "ziprecruiter_intel": 0.60,         # ZipRecruiter: candidate profile og:title
    "wellfound_intel": 0.65,            # Wellfound: talent profile og:title
    "hired_intel": 0.65,                # Hired: candidate profile og:title
    "toptal_intel": 0.65,               # Toptal: freelancer profile og:title
    "upwork_intel": 0.65,               # Upwork: freelancer profile og:title
    "fiverr_deep_intel": 0.65,          # Fiverr: gig seller profile og:title
    "freelancer_intel": 0.65,           # Freelancer.com: profile og:title
    "guru_intel": 0.60,                 # Guru: freelance profile og:title
    "people_per_hour_intel": 0.60,      # PeoplePerHour: freelancer profile og:title
    "workmarket_intel": 0.60,           # WorkMarket: contractor profile og:title
    "designs_99_intel": 0.60,           # 99designs: designer profile og:title
    # --- writing_publishing_intel.py: 15 arms ---
    "medium_deep_intel": 0.65,          # Medium og:title author name
    "substack_deep_intel": 0.65,        # Substack subdomain newsletter og:title
    "ghost_intel": 0.60,                # Ghost.io blog og:title
    "wordpress_deep_intel": 0.60,       # WordPress.com subdomain og:title
    "typepad_intel": 0.55,              # TypePad subdomain og:title
    "blogger_deep_intel": 0.55,         # Blogger profile og:title
    "write_as_intel": 0.60,             # Write.as profile og:title
    "dev_to_deep_intel": 0.68,          # DEV.to JSON API: real name + github + twitter
    "hashnode_intel": 0.65,             # Hashnode og:title
    "beehiiv_intel": 0.60,              # Beehiiv newsletter og:title
    "mirror_xyz_intel": 0.60,           # Mirror.xyz og:title
    "paragraph_xyz_intel": 0.55,        # Paragraph.xyz og:title
    "readable_intel": 0.50,             # Readable.com og:title
    "vocal_media_intel": 0.50,          # Vocal.media og:title
    "buttondown_intel": 0.60,           # Buttondown newsletter og:title
    # --- community_forum_intel.py: 15 arms ---
    "discourse_intel": 0.68,            # Discourse JSON API: username + name + post_count
    "flarum_intel": 0.55,               # Flarum community og:title
    "vanilla_forums_intel": 0.50,       # Vanilla Forums profile og:title
    "phpbb_intel": 0.50,                # phpBB profile og:title
    "xenforo_intel": 0.55,              # XenForo profile og:title
    "invision_intel": 0.55,             # Invision Community profile og:title
    "lemmy_deep_intel": 0.65,           # Lemmy JSON API: post_count + comment_count
    "beehaw_deep_intel": 0.60,          # Beehaw JSON API: post_count + comment_count
    "kbin_deep_intel": 0.60,            # Kbin.social og:title
    "lobsters_deep_intel": 0.68,        # Lobsters.rs JSON: karma + created + about
    "tildes_deep_intel": 0.60,          # Tildes.net og:title
    "saidit_deep_intel": 0.55,          # SaidIt about.json: karma counts
    "voat_deep_intel": 0.40,            # Voat archive (shutdown)
    "mefi_intel": 0.55,                 # MetaFilter profile og:title
    "slashdot_intel": 0.55,             # Slashdot profile og:title
    # --- sports_news_intel.py: 15 arms ---
    "twitch_deep_intel": 0.65,          # Twitch og:title + follower count
    "youtube_gaming_intel": 0.60,       # YouTube Gaming tab og:title
    "dlive_intel": 0.55,                # DLive og:title
    "trovo_intel": 0.55,                # Trovo og:title
    "kick_intel": 0.65,                 # Kick.com og:title + followers_count
    "rumble_intel": 0.60,               # Rumble og:title
    "odysee_intel": 0.60,               # Odysee og:title
    "bitchute_intel": 0.55,             # BitChute og:title + subscriber count
    "nicovideo_intel": 0.55,            # Niconico og:title
    "afreecatv_intel": 0.55,            # AfreecaTV og:title
    "nimo_intel": 0.50,                 # Nimo TV og:title
    "booyah_intel": 0.50,               # Booyah og:title
    "medal_intel": 0.55,                # Medal.tv og:title + clip count
    "outplayed_intel": 0.50,            # Outplayed.gg og:title
    "streamable_intel": 0.50,           # Streamable og:title
    # --- food_beverage_intel.py: 15 arms ---
    "yelp_profile_intel": 0.60,        # Yelp reviewer profile og:title + review count
    "zomato_intel": 0.60,              # Zomato food journal profile og:title
    "opentable_intel": 0.60,           # OpenTable diner reviews profile og:title
    "food52_intel": 0.60,              # Food52 community profile og:title
    "seriouseats_intel": 0.60,         # Serious Eats author profile og:title
    "epicurious_intel": 0.60,          # Epicurious contributor profile og:title
    "cookpad_intel": 0.60,             # Cookpad recipe user profile og:title
    "tasting_table_intel": 0.60,       # Tasting Table writer profile og:title
    "beeradvocate_intel": 0.60,        # BeerAdvocate member profile og:title
    "ratebeer_intel": 0.60,            # RateBeer user profile og:title
    "delish_intel": 0.60,              # Delish author profile og:title
    "kitchn_intel": 0.60,              # The Kitchn author profile og:title
    # --- pet_animal_intel.py: 15 pet/animal/veterinary arms ---
    "petfinder_intel": 0.63,          # Petfinder shelter og:title
    "dogster_intel": 0.62,            # Dogster dog community og:title
    "catster_intel": 0.62,            # Catster cat community og:title
    "purina_intel": 0.62,             # Purina pet author og:title
    "vetstreet_intel": 0.63,          # VetStreet vet author og:title
    "petmd_intel": 0.63,              # PetMD vet author og:title
    "iheartcats_intel": 0.62,         # iHeartCats blogger og:title
    "iheartdogs_intel": 0.62,         # iHeartDogs blogger og:title
    "barkpost_intel": 0.62,           # BarkPost dog author og:title
    "rover_intel": 0.65,              # Rover pet sitter og:title
    "wag_intel": 0.63,                # Wag! dog walker og:title
    "birdwatchingdaily_intel": 0.62,  # Bird Watching Daily author og:title
    "xeno_canto_intel": 0.65,         # Xeno-canto bird sound contributor og:title
    "ebird_intel": 0.65,              # eBird observation profile og:title
    "inaturalist_deep_intel": 0.70,   # iNaturalist JSON login/name
    # --- fitness_sport_tracking_intel.py: 15 arms ---
    "mapmyfitness_intel": 0.60,        # MapMyFitness fitness profile og:title
    "nike_run_club_intel": 0.60,       # Nike Run Club member profile og:title
    "adidas_running_intel": 0.60,      # Runtastic/Adidas Running profile og:title
    "garmin_connect_deep_intel": 0.65, # Garmin Connect athlete profile og:title (JSON API)
    "polar_flow_intel": 0.60,          # Polar Flow training log profile og:title
    "wahoo_intel": 0.60,               # Wahoo fitness profile og:title
    "sports_tracker_intel": 0.60,      # Sports Tracker activity profile og:title
    "endomondo_intel": 0.60,           # Endomondo workout profile og:title
    "fitbit_deep_intel": 0.60,         # Fitbit user profile og:title
    "whoop_intel": 0.60,               # WHOOP performance profile og:title
    "oura_ring_intel": 0.60,           # Oura Ring user profile og:title
    "eight_sleep_intel": 0.60,         # Eight Sleep app profile og:title
    # --- streaming_video_intel.py: 15 video streaming arms ---
    "youtube_channel_deep_intel": 0.70,  # YouTube oEmbed JSON → real channel name + URL
    "twitch_streamer_intel": 0.65,       # Twitch streamer og:title + follower count
    "dailymotion_intel": 0.68,           # Dailymotion JSON API → videos + followers
    "vimeo_deep_intel": 0.60,            # Vimeo og:title
    "peertube_intel": 0.65,              # PeerTube JSON API → name + followers
    "lbry_intel": 0.55,                  # Odysee/LBRY og:title
    "brightcove_intel": 0.40,            # Brightcove player check
    "wistia_intel": 0.50,                # Wistia channel og:title
    "uscreen_intel": 0.50,               # Uscreen streaming og:title
    "vzaar_intel": 0.40,                 # Vzaar video og:title
    "jwplayer_intel": 0.55,              # JW Player content feed JSON
    "kaltura_intel": 0.40,               # Kaltura CDN partner check
    "sproutvideo_intel": 0.40,           # SproutVideo profile og:title
    "vidyard_intel": 0.45,               # Vidyard share page og:title
    "vzaar_deep_intel": 0.40,            # Vzaar v.vzaar.com og:title
    # --- music_artist_intel.py: 15 music artist arms ---
    "spotify_artist_deep_intel": 0.65,   # Spotify oEmbed JSON
    "apple_music_artist_intel": 0.68,    # Apple Music iTunes JSON search
    "youtube_music_intel": 0.60,         # YouTube Music channel og:title
    "soundcloud_deep_intel": 0.65,       # SoundCloud oEmbed JSON
    "tidal_intel": 0.55,                 # TIDAL artist og:title
    "amazon_music_intel": 0.55,          # Amazon Music artist og:title
    "pandora_intel": 0.55,               # Pandora artist og:title
    "napster_intel": 0.50,               # Napster artist og:title
    "deezer_intel": 0.68,                # Deezer JSON API → fan + album count
    "audiomack_deep_intel": 0.60,        # AudioMack og:title
    "beatport_intel": 0.60,              # Beatport DJ og:title
    "traxsource_intel": 0.55,            # Traxsource artist og:title
    "resident_advisor_intel": 0.60,      # Resident Advisor DJ og:title
    "mixcloud_deep_intel": 0.68,         # Mixcloud JSON API → follower + listen count
    "bandlab_intel": 0.60,               # BandLab og:title
    # --- wearables_iot_intel.py: 15 wearables/IoT arms ---
    "smartthings_intel": 0.40,           # SmartThings account check
    "home_assistant_intel": 0.68,        # Home Assistant community Discourse JSON
    "hackaday_io_intel": 0.68,           # Hackaday.io JSON API → projects + followers
    "wyzecam_intel": 0.65,               # Wyze community Discourse JSON
    "arlo_intel": 0.50,                  # Arlo community og:title
    "ring_intel": 0.50,                  # Ring community og:title
    "nest_intel": 0.50,                  # Google Nest community og:title
    "hubitat_intel": 0.65,               # Hubitat community Discourse JSON
    "openhab_intel": 0.65,               # OpenHAB community Discourse JSON
    "apple_homekit_intel": 0.40,         # HomeKit community og:title
    "samsung_connect_intel": 0.40,       # Samsung Connect account check
    "philips_hue_intel": 0.50,           # Philips Hue developer community
    "vera_intel": 0.55,                  # Vera/Ezlo community Discourse JSON
    "wink_intel": 0.40,                  # Wink smart home og:title
    "particle_intel": 0.65,              # Particle IoT JSON API → username + name
    # sports celebrity
    "espn_athlete_intel": 0.60,          # ESPN athlete profile og:title
    "sofascore_intel": 0.70,             # SofaScore JSON API → real player name + team
    "transfermarkt_intel": 0.60,         # Transfermarkt football player search
    "sports_reference_intel": 0.60,      # Sports-Reference basketball/baseball search
    "nba_intel": 0.65,                   # NBA JSON API + profile search
    "fifa_intel": 0.55,                  # FIFA player profile og:title
    "chess_com_deep_intel": 0.75,        # Chess.com JSON API → real ratings
    "lichess_deep_intel": 0.75,          # Lichess JSON API → real ratings + name
    "faceit_deep_intel": 0.70,           # FACEIT JSON API → ELO + level
    "op_gg_deep_intel": 0.65,            # OP.GG LoL rank profile
    "trackmania_intel": 0.65,            # Trackmania.io JSON API → trophies
    # government_public_intel.py: 15 government/public records arms
    "govinfo_intel": 0.65,              # USA.gov jobs JSON API → title + org
    "opensecrets_intel": 0.60,          # OpenSecrets og:title → politician name
    "fec_intel": 0.70,                  # FEC JSON API → candidate name + party
    "congress_intel": 0.55,             # Congress.gov og:title → member name
    "whitehouse_intel": 0.55,           # WhiteHouse.gov og:title search result
    "govtrack_intel": 0.60,             # GovTrack.us og:title → legislator
    "ballot_pedia_intel": 0.55,         # Ballotpedia og:title → politician
    "open_data_intel": 0.65,            # Data.gov JSON API → dataset count
    "uk_parliament_intel": 0.60,        # UK Parliament og:title → MP name
    "eu_parliament_intel": 0.60,        # EU Parliament og:title → MEP name
    "world_bank_intel": 0.65,           # World Bank JSON API → project count
    "transparency_intel": 0.65,         # USASpending.gov JSON → agency name
    "open_corporates_deep_intel": 0.70, # OpenCorporates JSON → officer + company
    "sanction_list_intel": 0.70,        # OFAC SDN JSON API → sanction entity
    "integrity_watch_intel": 0.60,      # EU Integrity Watch MEP transparency
    # security_research_intel.py: 15 arms
    "hackerone_intel": 0.72,             # HackerOne JSON API → rep/rank
    "bugcrowd_intel": 0.65,              # Bugcrowd profile og:title + points
    "intigriti_intel": 0.60,             # Intigriti researcher profile
    "ctftime_intel": 0.70,               # CTFtime JSON API → team + country
    "vulnhub_intel": 0.50,               # VulnHub og:title search
    "exploit_db_intel": 0.68,            # Exploit-DB JSON API → exploit count
    "shodan_intel": 0.65,                # Shodan community profile
    "virustotal_intel": 0.65,            # VirusTotal community profile
    "snyk_intel": 0.55,                  # Snyk advisor og:title
    "securitytrails_intel": 0.55,        # SecurityTrails blog author
    "pwnedlabs_intel": 0.55,             # PwnedLabs profile
    "tryhackme_intel": 0.72,             # TryHackMe JSON API → existence check
    "hackthebox_intel": 0.65,            # HackTheBox profile og:title
    "root_me_intel": 0.65,               # Root-Me profile + score
    "pwn_college_intel": 0.60,           # pwn.college profile
    # --- genealogy_ancestry_intel.py: 15 genealogy/ancestry arms ---
    "ancestry_intel": 0.55,            # Ancestry.com og:title name search
    "findagrave_intel": 0.55,          # FindAGrave memorial og:title
    "familysearch_intel": 0.55,        # FamilySearch.org og:title
    "geni_intel": 0.55,                # Geni.com world tree og:title
    "wikitree_intel": 0.55,            # WikiTree person og:title
    "myheritage_intel": 0.55,          # MyHeritage family tree og:title
    "werelate_intel": 0.55,            # WeRelate wiki genealogy og:title
    "fold3_intel": 0.55,               # Fold3 military records og:title
    "newspapers_com_intel": 0.55,      # Newspapers.com archive og:title
    "archives_gov_intel": 0.55,        # National Archives catalog og:title
    "chronicling_america_intel": 0.65, # LoC Chronicling America JSON API
    "gramps_intel": 0.55,              # Gramps Discourse forum og:title
    "irishgenealogy_intel": 0.55,      # IrishGenealogy.ie records og:title
    "geneanet_intel": 0.55,            # Geneanet European genealogy og:title
    "rootsweb_intel": 0.55,            # RootsWeb surname index og:title
    # --- dating_niche_intel.py: 15 dating/social/niche platform arms ---
    "tinder_intel": 0.50,              # Tinder gotinder.com/@{h} og:title
    "hinge_intel": 0.50,              # Hinge hinge.co/{h} og:title
    "bumble_deep_intel": 0.50,        # Bumble /en/profile/{h} og:title
    "okcupid_intel": 0.50,            # OKCupid /profile/{h} og:title
    "plenty_of_fish_intel": 0.50,     # POF viewprofile.aspx og:title
    "grindr_intel": 0.50,             # Grindr /u/{h} og:title
    "scruff_intel": 0.50,             # SCRUFF /en/users/{h} og:title
    "her_app_intel": 0.50,            # HER weareher.com/@{h} og:title
    "badoo_intel": 0.50,              # Badoo /en/profile/{h} og:title
    "meetic_intel": 0.50,             # Meetic /en/profile/{h} og:title
    "match_intel": 0.50,              # Match.com /profile/index.aspx og:title
    "zoosk_intel": 0.50,              # Zoosk /dating-profiles/{h} og:title
    "coffee_meets_bagel_intel": 0.50, # CMB /profile/{h} og:title
    "eharmony_intel": 0.50,           # eHarmony /dating/member/profile/{h} og:title
    "lovoo_intel": 0.50,              # Lovoo /user/{h} og:title
    # gaming_hardware_intel.py: 14 arms
    "razer_intel": 0.50,                 # Razer Insider community
    "logitech_intel": 0.50,              # Logitech community
    "corsair_intel": 0.65,               # Corsair Discourse JSON API
    "asus_rog_intel": 0.50,              # ASUS ROG forum og:title
    "nvidia_intel": 0.65,                # NVIDIA developer Discourse JSON
    "amd_intel": 0.50,                   # AMD community og:title
    "steelseries_intel": 0.50,           # SteelSeries GG profile
    "pcmasterrace_intel": 0.65,          # PCPartPicker user builds
    "twitch_intel": 0.68,                # Twitch streamer og:title
    "discord_lookup_intel": 0.65,        # Discord/discords.com JSON
    "xbox_live_intel": 0.65,             # Xbox gamertag search
    "psn_intel": 0.65,                   # PSNProfiles trophy count
    "nintendo_intel": 0.50,              # Nintendo profile
    "gog_intel": 0.65,                   # GOG.com game library
    # lifestyle_fashion_intel.py: 15 arms
    "pinterest_deep_intel": 0.68,        # Pinterest JSON embedded data
    "tumblr_deep_intel": 0.65,           # Tumblr subdomain profile
    "lookbook_deep_intel": 0.60,         # Lookbook.nu fashion hype
    "polyvore_intel": 0.50,              # 21 Buttons fashion
    "depop_deep_intel": 0.65,            # Depop seller items
    "poshmark_deep_intel": 0.65,         # Poshmark closet followers
    "vinted_deep_intel": 0.60,           # Vinted secondhand
    "sephora_intel": 0.50,               # Sephora community
    "ulta_intel": 0.50,                  # Ulta Beauty community
    "beautylish_intel": 0.50,            # Beautylish makeup
    "stylewe_intel": 0.45,               # StyleWe profile
    "fashionbeans_intel": 0.50,          # FashionBeans author
    "coveteur_intel": 0.50,              # Coveteur author
    "hypebeast_intel": 0.55,             # Hypebeast streetwear
    "stockx_intel": 0.65,                # StockX sneaker seller
    # --- latin_american_intel.py: 15 LATAM/Spanish/Portuguese/global platform arms ---
    "mercadolibre_intel": 0.55,  # MercadoLibre seller og:title (LATAM eBay)
    "rappi_intel": 0.50,         # Rappi store profile og:title
    "cornershop_intel": 0.50,    # Cornershop shopper og:title
    "olx_intel": 0.55,           # OLX classifieds seller og:title
    "enjoei_intel": 0.55,        # Enjoei fashion marketplace og:title
    "elo7_intel": 0.55,          # Elo7 handmade marketplace og:title
    "ciao_intel": 0.50,          # Ciao reviewer profile og:title
    "taringa_intel": 0.55,       # Taringa! Spanish social og:title
    "letras_intel": 0.55,        # Letras.com music profile og:title
    "ifunny_intel": 0.55,        # iFunny meme community og:title
    "amino_intel": 0.55,         # Amino Apps community og:title
    "wattpad_intel": 0.60,       # Wattpad stories profile og:title
    "deviantart_intel": 0.60,    # DeviantArt artist profile og:title
    "twitter_latam_intel": 0.55, # Twitter/X handle via Nitter og:title
    "linkedin_latam_intel": 0.60, # LinkedIn profile og:title
    # --- environment_sustainability_intel.py: 15 environment/sustainability arms ---
    "inat_intel": 0.75,              # iNaturalist JSON API — observations + species count
    "ebirdlist_intel": 0.60,         # eBird profile og:title
    "alltrails_deep_intel": 0.65,    # AllTrails members og:title
    "strava_deep_intel": 0.65,       # Strava athlete og:title
    "peakbagger_intel": 0.55,        # Peakbagger mountaineering logbook og:title
    "summitpost_intel": 0.50,        # SummitPost climbing profile og:title
    "mountainproject_intel": 0.55,   # Mountain Project climber og:title
    "cragconnect_intel": 0.50,       # 8a.nu climbing logbook og:title
    "wildernessconnect_intel": 0.50, # Wilderness Connect user search og:title
    "globalforestwatch_intel": 0.50, # Global Forest Watch profile og:title
    "carbonfootprint_intel": 0.50,   # Carbon Independent profile og:title
    "replanet_intel": 0.50,          # Re:wild stories search og:title
    "climatecolab_intel": 0.50,      # MIT Climate CoLab member og:title
    "greenpeace_intel": 0.52,        # Greenpeace Community member og:title
    "treesforall_intel": 0.52,       # Trees for All participant og:title
    # academic_publisher_intel.py: 15 academic publisher / research database arms
    "ssrn_intel": 0.60,              # SSRN preprint server (econ/law)
    "zenodo_intel": 0.70,            # Zenodo open-access JSON API
    "figshare_intel": 0.60,          # Figshare data sharing
    "dryad_intel": 0.55,             # Dryad data repository search
    "osf_io_intel": 0.60,            # Open Science Framework profile
    "academia_edu_intel": 0.55,      # Academia.edu researcher search
    "mendeley_intel": 0.60,          # Mendeley reference manager
    "zotero_intel": 0.60,            # Zotero public library
    "pubpeer_intel": 0.55,           # PubPeer post-publication reviews
    "researchgate_deep_intel": 0.65, # ResearchGate researcher profile
    "loop_frontiers_intel": 0.60,    # Loop (Frontiers journal) author
    "nih_reporter_intel": 0.70,      # NIH grants database (public record)
    "springer_intel": 0.55,          # SpringerLink article search
    "wiley_intel": 0.55,             # Wiley Online Library author search
    "plos_intel": 0.55,              # PLOS ONE author article search
    # digital_nomad_remote_intel.py: 15 arms
    "nomadlist_intel": 0.72,             # Nomad List JSON API → city/country/trips
    "remote_ok_intel": 0.55,             # RemoteOK profile og:title
    "toptal_deep_intel": 0.60,           # Toptal freelancer profile
    "malt_intel": 0.60,                  # Malt European freelancer
    "contra_intel": 0.60,                # Contra independent work
    "99designs_intel": 0.60,             # 99designs designer profile
    "codementor_intel": 0.60,            # Codementor developer mentor
    "reedsy_intel": 0.55,                # Reedsy book professional
    "twine_intel": 0.50,                 # Twine creative freelancer
    "bark_intel": 0.50,                  # Bark.com local services
    "taskrabbit_intel": 0.55,            # TaskRabbit tasker
    "gigsalad_intel": 0.50,              # GigSalad entertainment
    "alignable_intel": 0.50,             # Alignable small business
    "proofhub_intel": 0.45,              # ProofHub project management
    "superpeer_intel": 0.60,             # Superpeer creator coaching
    "domain_intel": 0.50,                # Domain-based identity intel
    "news_mention_intel": 0.50,          # News mention tracking
    # --- local_business_intel.py: 15 local business directory / review platform arms ---
    "yelp_deep_intel": 0.55,            # Yelp user profile og:title
    "google_maps_intel": 0.55,          # Google Maps contributor og:title
    "tripadvisor_deep_intel": 0.55,     # TripAdvisor reviewer og:title
    "angi_intel": 0.50,                 # Angi pro profile og:title
    "homeadvisor_intel": 0.50,          # HomeAdvisor pro profile og:title
    "thumbtack_intel": 0.55,            # Thumbtack professional og:title
    "houzz_deep_intel": 0.55,           # Houzz professional og:title
    "hipages_intel": 0.50,              # hipages Australia trades og:title
    "bark_deep_intel": 0.52,            # Bark.com professional og:title
    "checkatrade_intel": 0.52,          # CheckATrade UK trades og:title
    "rated_people_intel": 0.52,         # Rated People UK og:title
    "bidvine_intel": 0.50,              # Bidvine pro service UK og:title
    "yellow_pages_intel": 0.55,         # Yellow Pages business og:title
    "bbb_deep_intel": 0.60,             # Better Business Bureau og:title
    "manta_intel": 0.52,                # Manta.com small business og:title
    # devops_infrastructure_intel.py: 14 arms
    "docker_hub_intel": 0.72,            # Docker Hub JSON API → repos count
    "hashicorp_intel": 0.68,             # HashiCorp Discourse JSON → post count
    "kubernetes_intel": 0.65,            # Kubernetes Discourse JSON
    "grafana_intel": 0.65,               # Grafana Discourse JSON
    "jenkins_intel": 0.65,               # Jenkins Discourse JSON
    "elastic_intel": 0.68,               # Elastic Discourse JSON
    "atlassian_intel": 0.60,             # Atlassian Community og:title
    "jfrog_intel": 0.55,                 # JFrog community og:title
    "cloudflare_community_deep_intel": 0.68, # Cloudflare Discourse JSON
    "mongo_intel": 0.68,                 # MongoDB Discourse JSON
    "redis_intel": 0.65,                 # Redis Forum Discourse JSON
    "cypress_intel": 0.55,               # Cypress blog author
    "sentry_intel": 0.55,                # Sentry answers author
    "postman_community_intel": 0.68,     # Postman Discourse JSON
    # automotive_intel.py: 14 arms
    "edmunds_intel": 0.55, "cars_com_intel": 0.55,
    "autotrader_intel": 0.55, "motorsport_intel": 0.65,
    "f1_fantasy_intel": 0.55, "bimmerpost_intel": 0.60,
    "ford_forum_intel": 0.65, "miata_net_intel": 0.60,
    "caranddriver_intel": 0.65, "topgear_intel": 0.65,
    "jalopnik_intel": 0.65, "hemmings_intel": 0.65,
    "bring_a_trailer_intel": 0.70, "rennlist_intel": 0.65,
    # --- creator_economy_intel.py: 15 bio-link / creator economy arms ---
    "gumroad_deep_intel": 0.68,
    "later_intel": 0.65,
    "lnk_bio_intel": 0.67,
    "tap_bio_intel": 0.65,
    "milkshake_intel": 0.65,
    "flavors_intel": 0.65,
    "fold_io_intel": 0.65,
    "typedream_intel": 0.65,
    "universe_intel": 0.65,
    "linktree_deep_profile_intel": 0.70,
    "beacons_deep_intel": 0.65,
    "carrd_deep_intel": 0.65,
    "about_me_deep_intel": 0.68,
    "bio_link_deep_intel": 0.65,
    # --- spiritual_wellness_intel.py: 10 new spiritual/wellness/crowdfunding arms ---
    "insight_timer_deep_intel": 0.55,       # Insight Timer teacher og:title
    "headspace_community_intel": 0.52,      # Headspace community member og:title
    "calm_intel_deep": 0.52,               # Calm community member og:title
    "mindbodyonline_intel": 0.52,           # MindBody wellness staff og:title
    "yoga_journal_intel": 0.55,             # Yoga Journal teacher og:title
    "gaia_intel": 0.55,                    # Gaia spiritual contributor og:title
    "eckharttv_intel": 0.52,               # Eckhart TV teacher og:title
    "chopra_intel": 0.52,                  # Chopra Center contributor og:title
    "sound_cloud_spiritual": 0.55,          # SoundCloud profile og:title
    "patreon_spiritual": 0.55,              # Patreon creator og:title
    # --- travel_adventure_intel.py: 15 travel/adventure/tourism platform arms ---
    "iata_intel": 0.65,
    "couchsurfing_intel": 0.68,
    "warmshowers_intel": 0.65,
    "travelfish_intel": 0.60,
    "lonely_planet_intel": 0.68,
    "roughguides_intel": 0.65,
    "matador_intel": 0.67,
    "travel_blog_intel": 0.60,
    "globalgrind_travel_intel": 0.58,
    "thorn_tree_intel": 0.65,
    "world_nomads_intel": 0.65,
    "kayak_intel": 0.60,
    "hostelworld_intel": 0.60,
    "booking_com_intel": 0.65,
    "wikivoyage_intel": 0.68,
    # --- blockchain_web3_intel.py: 13 new Web3/NFT/DeFi arms ---
    "rarible_intel": 0.57,                 # Rarible creator og:title
    "foundation_intel": 0.57,              # Foundation.app NFT artist og:title
    "superrare_intel": 0.57,               # SuperRare artist og:title
    "nifty_gateway_intel": 0.55,           # Nifty Gateway profile og:title
    "zora_intel": 0.57,                    # Zora NFT creator og:title
    "lens_intel": 0.68,                    # Lens Protocol JSON API → identity
    "mirror_xyz_intel": 0.60,              # Mirror.xyz writer og:title
    "paragraph_xyz_intel": 0.58,           # Paragraph.xyz newsletter og:title
    "gitcoin_intel": 0.55,                 # Gitcoin grants og:title
    "dework_intel": 0.57,                  # Dework DAO contributor og:title
    "coordinape_intel": 0.55,              # Coordinape DAO team og:title
    "guild_xyz_intel": 0.57,               # Guild.xyz community og:title
    "snapshot_intel": 0.55,                # Snapshot governance voter og:title
    # --- education_deep_intel.py: 15 education/learning/certification platform arms ---
    "udemy_intel": 0.70,                   # Udemy instructor og:title (real name + courses!)
    "coursera_intel_deep": 0.68,           # Coursera instructor og:title
    "edx_intel": 0.65,                     # edX learner og:title
    "pluralsight_intel": 0.70,             # Pluralsight author og:title (real name!)
    "skillshare_intel": 0.67,              # Skillshare teacher og:title
    "khan_academy_intel": 0.65,            # Khan Academy learner og:title
    "codecademy_intel": 0.65,              # Codecademy learner og:title
    "treehouse_intel": 0.67,               # Treehouse student og:title
    "freeCodeCamp_intel": 0.68,            # freeCodeCamp news author og:title (real name!)
    "sololearn_intel": 0.65,               # SoloLearn coder og:title
    "brilliant_intel": 0.65,               # Brilliant.org learner og:title
    "quizlet_intel": 0.67,                 # Quizlet flashcard creator og:title
    "open_university_intel": 0.65,         # Open University learner og:title
    "futurelearn_intel": 0.65,             # FutureLearn learner og:title
    "credly_intel": 0.72,                  # Credly badge profile og:title (real name + certs!)
    # --- east_asian_intel.py: 15 Japanese/Korean/Chinese platform arms ---
    "niconico_intel": 0.60,               # NicoNico JP video user og:title
    "pixiv_intel": 0.62,                  # Pixiv JP art user og:title
    "booth_pm_intel": 0.60,              # Booth.pm JP indie store og:title
    "fantia_intel": 0.58,                 # Fantia JP creator fanclub og:title
    "skeb_intel": 0.60,                   # Skeb.jp JP commission og:title
    "marshmallow_qa_intel": 0.58,        # Marshmallow.qa anonymous Q&A og:title
    "naver_intel": 0.55,                  # Naver KR portal blog og:title
    "kakao_story_intel": 0.60,           # Kakao Story KR social og:title
    "weibo_cn_intel": 0.62,              # Weibo CN microblog og:title
    "zhihu_cn_intel": 0.60,             # Zhihu CN Q&A og:title
    "bilibili_space_intel": 0.62,       # Bilibili CN video space og:title
    "douyin_user_intel": 0.60,          # Douyin TikTok CN user og:title
    "vtuber_wiki_intel": 0.57,          # VTuber Wiki user og:title
    "twitter_ja_intel": 0.60,           # Twitter/X JP alias og:title
    "line_at_intel": 0.58,              # LINE Official account og:title
    # fintech_analyst_intel.py: 13 arms
    "seeking_alpha_intel": 0.68,
    "motley_fool_intel": 0.68,
    "investopedia_intel": 0.68,
    "tradingview_deep_intel": 0.68,
    "stocktwits_intel": 0.68,
    "marketwatch_intel": 0.68,
    "coingecko_deep_intel": 0.68,
    "coinmarketcap_intel": 0.68,
    "messari_intel": 0.68,
    "morning_star_intel": 0.68,
    "bloomberg_intel": 0.68,
    "forbes_intel": 0.68,
    "yahoo_finance_intel": 0.68,
    # --- professional_niche_intel.py: 15 niche professional networking arms ---
    "xing_intel": 0.68,              # XING European professional og:title (real name + role!)
    "viadeo_intel": 0.65,            # Viadeo French professional og:title
    "alignable_deep_intel": 0.60,    # Alignable small business og:title
    "bark_deep_intel": 0.62,         # Bark.com expert marketplace og:title
    "experts_exchange_intel": 0.65,  # Experts Exchange IT community og:title
    "codeproject_intel": 0.65,       # CodeProject developer og:title
    "dzone_intel": 0.65,             # DZone tech author og:title
    "infoq_intel": 0.65,             # InfoQ tech contributor og:title
    "techrepublic_intel": 0.63,      # TechRepublic author og:title
    "smashing_magazine_intel": 0.65, # Smashing Magazine author og:title
    "css_tricks_intel": 0.63,        # CSS-Tricks author og:title
    "uxdesign_intel": 0.62,          # UX Collective author og:title
    "product_hunt_deep_intel": 0.68, # Product Hunt maker og:title
    "indie_hackers_intel": 0.70,     # Indie Hackers founder og:title
    "betalist_intel": 0.60,          # BetaList startup founder og:title
    # --- legal_professional_intel.py: 15 legal/court/professional licensing arms ---
    "avvo_intel": 0.68,             # Avvo lawyer profile og:title
    "martindale_intel": 0.65,       # Martindale-Hubbell lawyer search og:title
    "findlaw_intel": 0.65,          # FindLaw attorney directory og:title
    "justia_intel": 0.67,           # Justia lawyer profile og:title
    "law_com_intel": 0.65,          # Law.com author profile og:title
    "above_law_intel": 0.63,        # Above the Law contributor og:title
    "lexology_intel": 0.65,         # Lexology author og:title
    "courtlistener_intel": 0.60,    # CourtListener PACER search og:title
    "recap_intel": 0.58,            # RECAP docket search og:title
    "casetext_intel": 0.58,         # Casetext legal research og:title
    "patent_full_intel": 0.70,      # Google Patents inventor JSON cluster
    "trademark_intel": 0.65,        # USPTO TSDR trademark og:title
    "open_secrets_pac_intel": 0.65, # OpenSecrets donor/PAC og:title
    "npi_intel": 0.70,              # NPI Registry physician JSON result_count+name
    "license_intel": 0.55,          # License.gov WA professional license og:title
    # --- podcast_media_intel.py: 15 podcast/video/audio media arms ---
    "anchor_fm_intel": 0.60,         # Anchor.fm/Spotify podcast host og:title
    "buzzsprout_intel": 0.60,        # Buzzsprout podcast host og:title
    "spreaker_intel": 0.60,          # Spreaker radio/podcast og:title
    "transistorfm_intel": 0.60,      # Transistor.fm podcast show og:title
    "castos_intel": 0.55,            # Castos podcast platform og:title
    "captivate_intel": 0.60,         # Captivate.fm podcast og:title
    "libsyn_intel": 0.60,            # Libsyn podcast host subdomain og:title
    "podchaser_intel": 0.65,         # Podchaser podcast creator og:title
    "listen_notes_intel": 0.55,      # Listen Notes podcast directory og:title
    "podcast_index_intel": 0.65,     # Podcast Index JSON title from first result
    "vimeo_deep_intel": 0.60,        # Vimeo video creator og:title
    "dailymotion_intel": 0.60,       # Dailymotion video channel og:title
    "rumble_intel": 0.60,            # Rumble video platform og:title
    "odysee_intel": 0.60,            # Odysee/LBRY decentralized video og:title
    "bitchute_intel": 0.55,          # BitChute video platform og:title
    # tech_media_intel.py: 13 arms
    "techcrunch_intel": 0.68,
    "the_verge_intel": 0.68,
    "wired_intel": 0.68,
    "ars_technica_intel": 0.68,
    "engadget_intel": 0.68,
    "gizmodo_intel": 0.68,
    "mit_tech_review_intel": 0.68,
    "zdnet_intel": 0.68,
    "computerworld_intel": 0.68,
    "infoworld_intel": 0.68,
    "ieee_spectrum_intel": 0.68,
    "science_daily_intel": 0.68,
    "new_scientist_intel": 0.68,
    # --- book_author_intel.py: 13 book/author/fiction platform arms ---
    "leafmarks_intel": 0.65,         # Leafmarks book tracker og:title
    "wattpad_deep_intel": 0.68,      # Wattpad stories: og:title strips " | Wattpad"
    "archiveofourown_intel": 0.70,   # AO3 author: og:title strips " - Archive of Our Own"
    "inkitt_intel": 0.65,            # Inkitt fiction author og:title
    "tapas_intel": 0.65,             # Tapas comics/stories: og:title strips " | Tapas"
    "webtoons_intel": 0.65,          # Webtoon Canvas creator og:title
    "amazon_author_intel": 0.72,     # Amazon Author Central: og:title strips " - Amazon.com"
    "smashwords_intel": 0.65,        # Smashwords indie publisher og:title
    "draft2digital_intel": 0.65,     # Draft2Digital indie author og:title
    # --- nonprofit_activism_intel.py: 15 nonprofit/activism/charity arms ---
    "idealist_intel": 0.60,          # Idealist.org volunteer/nonprofit og:title
    "volunteermatch_intel": 0.58,    # VolunteerMatch volunteer og:title
    "globalgiving_intel": 0.60,      # GlobalGiving fundraiser og:title
    "crowdrise_intel": 0.62,         # GoFundMe/CrowdRise fundraiser og:title
    "justgiving_intel": 0.63,        # JustGiving UK charity fundraiser og:title
    "virgin_money_giving_intel": 0.58, # Virgin Money Giving fundraiser og:title
    "razoo_intel": 0.57,             # Razoo.com fundraising team og:title
    "rally_intel": 0.58,             # Rally.org cause fundraiser og:title
    "causes_intel": 0.60,            # Causes.com campaigner og:title
    "actblue_intel": 0.65,           # ActBlue political fundraiser og:title
    "fundly_intel": 0.57,            # Fundly.com fundraiser og:title
    "mightycause_intel": 0.60,       # MightyCause nonprofit user og:title
    "charity_navigator_intel": 0.63, # Charity Navigator EIN og:title
    "guidestar_intel": 0.63,         # GuideStar/Candid nonprofit og:title
    "causeiq_intel": 0.62,           # CauseIQ JSON name from EIN search
    # real_estate_intel.py: 13 arms
    "zillow_intel": 0.62,
    "trulia_intel": 0.62,
    "realtor_com_intel": 0.62,
    "redfin_intel": 0.62,
    "apartments_intel": 0.62,
    "loopnet_intel": 0.62,
    "costar_intel": 0.62,
    "biggerpockets_intel": 0.62,
    "curbed_intel": 0.62,
    "point2homes_intel": 0.62,
    "rightmove_intel": 0.62,
    "zoopla_intel": 0.62,
    "domain_com_au_intel": 0.62,
    # medical_health_intel.py: 13 arms
    "healthgrades_intel": 0.68,
    "zocdoc_intel": 0.68,
    "doximity_intel": 0.68,
    "ratemds_intel": 0.68,
    "vitals_intel": 0.68,
    "webmd_intel": 0.68,
    "patients_like_me_intel": 0.68,
    "iherb_intel": 0.68,
    "examine_intel": 0.68,
    "practo_intel": 0.68,
    "medscape_intel": 0.68,
    "allnurses_intel": 0.68,
    "pharmacy_intel": 0.68,
    # --- indian_subcontinent_intel.py: 15 Indian/South Asian platform arms ---
    "sharechat_intel": 0.62,
    "moj_intel": 0.60,
    "chingari_intel": 0.60,
    "roposo_intel": 0.60,
    "koo_intel": 0.62,
    "naukri_intel": 0.68,
    "shine_intel": 0.65,
    "internshala_intel": 0.65,
    "iimjobs_intel": 0.66,
    "glassdoor_india_intel": 0.65,
    "indiamart_intel": 0.64,
    "quora_india_intel": 0.63,
    "scroll_in_intel": 0.62,
    "the_wire_intel": 0.62,
    "ndtv_intel": 0.62,
    # african_middleeast_intel
    "telegram_channel_intel": 0.60, "wechat_intel": 0.58,
    "vk_deep_intel": 0.62, "ok_ru_intel": 0.60,
    "nairaland_intel": 0.60, "jiji_intel": 0.60,
    "jumia_intel": 0.60, "konga_intel": 0.60,
    "olx_nigeria_intel": 0.60, "bayt_intel": 0.62,
    "naukrigulf_intel": 0.62, "wuzzuf_intel": 0.62,
    "waseet_intel": 0.60, "dubizzle_intel": 0.62,
    "souq_intel": 0.68,
    # sports_analytics_intel.py: 13 arms
    "fivethirtyeight_intel": 0.65,
    "the_athletic_intel": 0.65,
    "bleacher_report_intel": 0.65,
    "sports_reference_intel": 0.65,
    "basketball_ref_intel": 0.65,
    "pro_football_ref_intel": 0.65,
    "baseball_ref_intel": 0.65,
    "hockey_ref_intel": 0.65,
    "fbref_intel": 0.65,
    "understat_intel": 0.65,
    "sofascore_intel": 0.65,
    "whoscored_intel": 0.65,
    "transfermarkt_intel": 0.65,
    # --- russian_easteurope_intel.py: 15 Russian/Eastern European platform arms ---
    "vk_intel": 0.68, "ok_ru_deep_intel": 0.65,
    "mail_ru_intel": 0.63, "yandex_zen_intel": 0.62,
    "habr_intel": 0.65, "pikabu_intel": 0.63,
    "dtf_intel": 0.62, "vc_ru_intel": 0.62,
    "spark_ru_intel": 0.61, "freelancehunt_intel": 0.63,
    "work_ua_intel": 0.61, "dou_ua_intel": 0.64,
    "djinni_intel": 0.63, "robota_ua_intel": 0.61,
    "telegram_intel": 0.68,
    # --- southeast_asian_intel.py: 15 Southeast Asian platform arms ---
    "tokopedia_intel": 0.68, "bukalapak_intel": 0.65,
    "shopee_intel": 0.67, "lazada_intel": 0.65,
    "carousell_intel": 0.64, "kaskus_intel": 0.63,
    "loket_intel": 0.62, "grab_intel": 0.64,
    "foodpanda_intel": 0.63, "mudah_intel": 0.62,
    "iproperty_intel": 0.62, "pantip_intel": 0.63,
    "wongnai_intel": 0.62, "tiki_vn_intel": 0.65,
    "sendo_intel": 0.60,
    # --- film_entertainment_intel.py: 15 film/TV/anime/entertainment arms ---
    "imdb_intel": 0.70,              # IMDb person JSON search API
    "letterboxd_intel": 0.68,        # Letterboxd film critic og:title
    "icheckmovies_intel": 0.65,      # iCheckMovies film tracker og:title
    "filmaffinity_intel": 0.65,      # FilmAffinity movie ratings og:title
    "trakt_tv_intel": 0.68,          # Trakt.tv TV/movie tracker og:title
    "simkl_intel": 0.65,             # Simkl anime/TV tracker og:title
    "animeplanet_intel": 0.65,       # Anime-Planet user og:title
    "myanimelist_intel": 0.68,       # MyAnimeList member og:title
    "anilist_intel": 0.70,           # AniList GraphQL API user
    "anidb_intel": 0.65,             # AniDB anime database og:title
    "kitsu_intel": 0.65,             # Kitsu anime social og:title
    "criticker_intel": 0.63,         # Criticker film critic og:title
    "metacritic_intel": 0.65,        # Metacritic user og:title
    "rotten_tomatoes_intel": 0.65,   # Rotten Tomatoes critic og:title
    "fandango_intel": 0.62,          # Fandango moviegoer og:title
    # alt_social_intel.py new arms
    "signal_intel": 0.55,
    "matrix_org_intel": 0.55,
    "element_io_intel": 0.55,
    "wire_intel": 0.55,
    "threema_intel": 0.55,
    "minds_intel": 0.55,
    "gettr_intel": 0.55,
    "truth_social_intel": 0.55,
    "rumble_profile_intel": 0.55,
    "clouthub_intel": 0.55,
    "spreely_intel": 0.55,
    "franksocial_intel": 0.55,
    # --- crypto_social_intel.py: 15 crypto/DeFi/Web3 arms ---
    "bitfinex_intel": 0.62, "kucoin_intel": 0.63,
    "crypto_twitter_intel": 0.65, "nansen_intel": 0.65,
    "dune_intel": 0.65, "flipside_intel": 0.63,
    "huobi_intel": 0.62, "bybit_intel": 0.63,
    "okx_intel": 0.63,
    # fashion_beauty_intel.py: 15 arms
    "lookbook_intel": 0.65,
    "chicisimo_intel": 0.65,
    "fashionista_intel": 0.65,
    "vogue_intel": 0.65,
    "harpers_bazaar_intel": 0.65,
    "elle_intel": 0.65,
    "refinery29_intel": 0.65,
    "net_a_porter_intel": 0.65,
    "hypebeast_intel": 0.65,
    "hypebae_intel": 0.65,
    "highsnobiety_intel": 0.65,
    "complex_intel": 0.65,
    "depop_intel": 0.65,
    "poshmark_intel": 0.65,
    "thredup_intel": 0.65,
    "iracingsim_intel": 0.63, "rf2_intel": 0.60, "assetto_corsa_intel": 0.62,
    "motorsport_games_intel": 0.60, "dirt_rally_intel": 0.58,
    "gran_turismo_intel": 0.63, "forza_intel": 0.62,
    "nascar_intel": 0.63, "indycar_intel": 0.62, "f1_forum_intel": 0.63,
    "autosport_intel": 0.62, "speedhive_intel": 0.61,
    "pitskill_intel": 0.62, "simresults_intel": 0.60, "traxion_intel": 0.65,
    # --- productivity_tools_intel.py: 15 productivity/SaaS platform arms ---
    "notion_intel": 0.65, "airtable_intel": 0.63,
    "monday_intel": 0.70, "asana_intel": 0.70,
    "basecamp_intel": 0.63, "trello_intel": 0.65,
    "zapier_intel": 0.70, "hubspot_intel": 0.63,
    "salesforce_intel": 0.62, "zendesk_intel": 0.62,
    "freshdesk_intel": 0.62, "intercom_intel": 0.63,
    "clickup_intel": 0.63, "typeform_intel": 0.70,
    "pipedrive_intel": 0.70,
    # --- tabletop_rpg_intel.py: 15 tabletop RPG/board game/miniature wargaming arms ---
    "bgg_intel": 0.68,           # BoardGameGeek user og:title
    "rpggeek_intel": 0.67,       # RPGGeek user og:title
    "dnd_beyond_intel": 0.67,    # D&D Beyond characters og:title
    "roll20_intel": 0.65,        # Roll20.net tabletop user og:title
    "foundry_intel": 0.65,       # Foundry VTT community og:title
    "fantasy_grounds_intel": 0.63,  # Fantasy Grounds forum og:title
    "dmsguild_intel": 0.65,      # DMsGuild publisher og:title
    "drivethrurpg_intel": 0.65,  # DriveThruRPG publisher og:title
    "warhammerworld_intel": 0.63, # Warhammer Community author og:title
    "bolter_intel": 0.62,        # Bolter & Chainsword WH40k og:title
    "dakkadakka_intel": 0.62,    # DakkaDakka miniatures og:title
    "tga_intel": 0.62,           # The Grand Alliance AoS og:title
    "reddit_rpg_intel": 0.60,    # Reddit RPG user og:title
    "critical_role_intel": 0.63, # Critical Role community og:title
    "nerdist_intel": 0.60,       # Nerdist D&D author og:title
    # data_science_intel.py: 15 arms
    "paperswithcode_intel": 0.68,
    "wandb_intel": 0.68,
    "roboflow_intel": 0.68,
    "colab_intel": 0.68,
    "datahub_intel": 0.68,
    "data_world_intel": 0.68,
    "mode_analytics_intel": 0.68,
    "hex_intel": 0.68,
    "deepnote_intel": 0.68,
    "observable_intel": 0.68,
    "neptune_ai_intel": 0.68,
    "mlflow_intel": 0.68,
    "towards_data_science_intel": 0.68,
    # --- outdoor_adventure_intel.py: 15 outdoor/climbing/hiking/skiing arms ---
    "mountain_project_intel": 0.68,  # Mountain Project climber og:title
    "theCrag_intel": 0.65,           # theCrag.com climber og:title
    "summit_post_intel": 0.65,       # SummitPost mountaineer og:title
    "peakbagger_deep_intel": 0.63,   # Peakbagger climber og:title
    "hikr_org_intel": 0.62,          # Hikr.org hiking trails user og:title
    "gaiagps_intel": 0.63,           # Gaia GPS tracks user og:title
    "outdooractive_intel": 0.65,     # Outdooractive author og:title
    "trailhead_intel": 0.62,         # REI Trailhead community og:title
    "backcountry_intel": 0.62,       # Backcountry.com contributor og:title
    "rei_intel": 0.63,               # REI expert blog og:title
    "bivouac_intel": 0.63,           # Bivouac.com mountaineering og:title
    "snowbrains_intel": 0.62,        # Snowbrains skiing author og:title
    "powder_intel": 0.62,            # Powder Magazine ski author og:title
    "surfline_intel": 0.62,          # Surfline surf news author og:title
    "gripped_intel": 0.60,           # Gripped climbing magazine author og:title
    # --- photo_sharing_intel.py: 15 photo sharing/photography community arms ---
    "fivehundredpx_intel": 0.68,     # 500px photographer og:title
    "flickr_deep_intel": 0.68,       # Flickr photo stream og:title
    "smugmug_intel": 0.65,           # SmugMug gallery og:title
    "zenfolio_intel": 0.65,          # Zenfolio gallery og:title
    "photo_net_intel": 0.63,         # Photo.net portfolio og:title
    "onex_intel": 0.65,              # 1X.com photographer og:title
    "gurushots_intel": 0.63,         # GuruShots competition og:title
    "lomography_intel": 0.62,        # Lomography community og:title
    "dpreview_intel": 0.65,          # DPReview forum og:title
    "photographytalk_intel": 0.62,   # PhotographyTalk og:title
    "digitalrev_intel": 0.63,        # DigitalRev photographer og:title
    "pixelz_intel": 0.63,            # Pixelz.com photo editor og:title
    "gopro_intel": 0.65,             # GoPro community og:title
    "dji_intel": 0.68,               # DJI SkyPixel drone og:title
    "natgeo_intel": 0.70,            # National Geographic photographer og:title
    # music_dj_intel.py: 15 arms
    "djtechtools_intel": 0.65,
    "landr_intel": 0.65,
    "soundbetter_intel": 0.65,
    # --- hr_recruiting_intel.py: 15 HR/recruiting/talent/job platform arms ---
    "toptal_intel": 0.70,            # Toptal freelancer og:title
    "indeed_profile_intel": 0.65,   # Indeed resume og:title
    "hired_intel": 0.68,            # Hired.com talent og:title
    "angel_list_intel": 0.65,       # AngelList/Wellfound og:title
    "dice_intel": 0.63,             # Dice tech jobs og:title
    "monster_intel": 0.62,          # Monster.com profile og:title
    "ziprecruiter_intel": 0.63,     # ZipRecruiter profile og:title
    "glassdoor_profile_intel": 0.65,# Glassdoor profile og:title
    "linkedin_recruiter_intel": 0.70,# LinkedIn public profile og:title
    "behance_work_intel": 0.68,     # Behance creative work og:title
    "portfolio_box_intel": 0.63,    # PortfolioBox og:title
    "coroflot_intel": 0.63,         # Coroflot design portfolio og:title
    "creativepool_intel": 0.62,     # Creative Pool og:title
    "carbonmade_intel": 0.65,       # Carbonmade portfolio og:title
    "about_me_intel": 0.65,         # About.me personal page og:title
    # --- genealogy_dna_intel.py: 15 genealogy/ancestry/DNA arms ---
    "ancestry_intel": 0.65,         # Ancestry.com public tree og:title
    "findagrave_intel": 0.63,       # Find A Grave contributor og:title
    "wikitree_intel": 0.62,         # WikiTree genealogist og:title
    "familysearch_intel": 0.65,     # FamilySearch profile og:title
    "geni_intel": 0.65,             # Geni.com family tree og:title
    "myheritage_intel": 0.67,       # MyHeritage genealogy og:title
    "werelate_intel": 0.60,         # WeRelate genealogy wiki og:title
    "billiongraves_intel": 0.62,    # BillionGraves volunteer og:title
    "geneanet_intel": 0.63,         # Geneanet family tree og:title
    "gramps_intel": 0.60,           # Gramps genealogy wiki og:title
    "chronicling_intel": 0.62,      # Chronicling America contributor og:title
    "fold3_intel": 0.65,            # Fold3 military records og:title
    "newspapers_intel": 0.63,       # Newspapers.com contributor og:title
    "archives_intel": 0.63,         # Archives.com profile og:title
    "familyecho_intel": 0.68,       # Family Echo tree og:title
    # food_cooking_intel.py: 15 arms
    "bon_appetit_intel": 0.63,
    "food_network_intel": 0.63,
    "tasty_intel": 0.63,
    "yummly_intel": 0.63,
    "spoonacular_intel": 0.63,
    "tripadvisor_food_intel": 0.63,
    # home_diy_intel.py: 15 arms
    "architectural_digest_intel": 0.63,
    "design_milk_intel": 0.63,
    "dezeen_intel": 0.63,
    "archdaily_intel": 0.63,
    "freshome_intel": 0.63,
    "instructables_intel": 0.63,
    "hackaday_intel": 0.63,
    "adafruit_intel": 0.63,
    "thingiverse_intel": 0.63,
    "printables_intel": 0.63,
    "cults3d_intel": 0.63,
    # mental_health_intel.py: 15 arms
    "betterhelp_intel": 0.60,
    "talkspace_intel": 0.60,
    "psychologytoday_intel": 0.62,
    "therapist_intel": 0.60,
    "goodtherapy_intel": 0.60,
    "calm_intel": 0.60,
    "headspace_intel": 0.60,
    "happify_intel": 0.58,
    "moodfit_intel": 0.58,
    "sanvello_intel": 0.58,
    "youper_intel": 0.58,
    "woebot_intel": 0.60,
    "resilience_intel": 0.60,
    "nami_intel": 0.62,
    "verywellmind_intel": 0.65,
    # --- polyglot_language_intel.py: additional arms not yet registered ---
    "speaky_intel": 0.62, "lang8_intel": 0.62, "lernu_intel": 0.60,
    "esperanto_intel": 0.60, "anki_intel": 0.65,
    "rosetta_stone_intel": 0.62, "babbel_intel": 0.63,
    "forvo_intel": 0.68, "omniglot_intel": 0.62, "fluentin3months_intel": 0.63,
}

DEFAULT_PRIOR = 0.35

# How far the wildfire may walk, and how much of the clock one kind of node may take.
# A single global count of handle expansions is not a depth: after three handles had been
# asked about, a fourth handle - a different account, found later - was never asked about at
# all, so the search stopped spreading while the graph was still growing. Depth bounds the
# walk; the per-kind cap bounds the clock.
MAX_NODE_DEPTH = 4
EXPANSION_CAP = {"handle": 8, "name": 4, "domain": 4}

# A lead reached from a node we have proved is worth asking about, but it has to lose to the
# work that is already proved: a link on a profile is a guess about where the person also
# is, and a guess must not outrank a confirmed account for the clock. So it runs at a
# discount, and at a measured-yield scheduler that means it runs last.
LEAD_DISCOUNT = 0.5


def may_expand(node, expanded: dict, parent_confirmed: bool = False) -> bool:
    """Whether this node's arms should be asked about it now.

    The seed (no parent) always expands. A name is a search key so it also expands
    before confirmation. Everything else must be confirmed or have a confirmed parent.
    """
    if node.expanded:
        return False
    is_seed = getattr(node, "depth", 1) == 0  # depth-0 node is the user's direct input
    if (not is_seed and node.kind != "email" and node.kind != "name"
            and not node.confirmed() and not parent_confirmed):
        # A name is a search key; a lead hanging off a proved node is a guess worth one
        # cheap question. Everything else has to be confirmed before it spends the clock.
        return False
    if node.depth > MAX_NODE_DEPTH:
        return False
    cap = EXPANSION_CAP.get(node.kind)
    return cap is None or expanded.get(node.kind, 0) < cap


def domain_of(arm: str) -> str:
    """The domain that owns an arm. Unknown arms go to personal rather than nowhere."""
    return ARM_DOMAIN.get(arm, "personal")


def prior(arm: str) -> float:
    return float(YIELD_PRIOR.get(arm, DEFAULT_PRIOR))


def jobs_for(node_kind: str, arms) -> list:
    """(arm, domain, score) for every arm that can be asked about this kind of node."""
    out = []
    for arm in arms:
        out.append((arm, domain_of(arm), prior(arm)))
    return out


def orphans(arms) -> list:
    """Arms with no domain. Empty is the only acceptable answer; a test asserts it."""
    return [a for a in arms if a not in ARM_DOMAIN]

