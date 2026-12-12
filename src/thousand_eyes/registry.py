"""The registry - one place that declares every free, keyless source."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Awaitable, Callable

from .http import Client
from .models import ModuleResult

ModuleFn = Callable[[Client, str], Awaitable[ModuleResult]]


@dataclass(frozen=True)
class ModuleSpec:
    name: str
    seeds: tuple
    fn: ModuleFn
    kind: str
    weight: int = 1


def _load():
    from .modules import (
        emailrep, gravatar, pgp_keys, mail_posture, hudson_rock, xposedornot, xposedornot_analytics, leakcheck,
        pwned_password, crtsh, rdap_domain, github_user, keybase, bluesky,
        mastodon, hackernews, stackexchange, telegram, reddit_arctic,
        ahmia, urlscan, internetdb, hackertarget, wayback, searx, dorks, wikidata, wikipedia, companies_house, sec_fulltext,
        opensanctions, gleif, orcid, gdelt, courtlistener, npm_user, wmn_sweep,
        sherlock_sweep,
        maigret_sweep,
        phone_meta, recovery_probe, bio_dorks,
        chess_com, lichess, codeberg, devto, steam, namemc, user_scanner, ransomware, circadian,
        gitlab, dockerhub,
        github_commits, openalex, huggingface, semantic_scholar, brave, brave_dorks,
        yandex_reverse, naver, ubuntu_keyserver, bluesky_name, mastodon_search,
        social_dorks,
        instagram, twitter_profile, tiktok_profile, snapchat_profile,
        telegram_profile, youtube_profile, reddit_profile, medium_profile,
        twitch_profile, pinterest_profile, scrape_url,
    )
    from .modules.holehe_arm import holehe
    from .modules.social_analyzer_arm import social_analyzer_sweep
    from .modules.deep_enrich import (
        linkedin_public, reddit_deep, spotify_public,
        github_orgs, github_repos_stats,
    )
    from .modules.maigret_sweep import maigret_sweep
    from .modules.wayback_arm import wayback_profile
    from .modules.social_graph import github_social_graph, reddit_activity
    from .modules.phone_osint import truecaller_lookup
    from .modules.paste_search import paste_search
    from .modules.nexfil_sweep import nexfil_sweep
    from .modules.socialscan_arm import socialscan_email
    from .modules.osrf_sweep import osrf_sweep
    from .modules.deep_dorks import deep_dorks
    from .modules.email_hunter import email_hunter
    from .modules.data_broker import data_broker_check
    from .modules.github_search import github_code_search
    from .modules.telegram_search import telegram_deep_search
    from .modules.pypi_npm import pypi_npm_search
    from .modules.specialist_platforms import specialist_sweep
    from .modules.dns_recon import dns_recon
    from .modules.bio_fingerprint import bio_fingerprint
    from .modules.ip_intel import ip_intel
    from .modules.news_dorks import news_dorks
    from .modules.whois_pivot import whois_pivot
    from .modules.gmail_osint import gmail_osint
    from .modules.github_extended import github_extended
    from .modules.avatar_search import avatar_search
    from .modules.stackoverflow_deep import stackoverflow_deep
    from .modules.medium_deep import medium_deep
    from .modules.fediverse_search import fediverse_search
    from .modules.google_maps_reviews import google_maps_reviews
    from .modules.phone_deep import phone_deep
    from .modules.paste_intel import paste_intel
    from .modules.activity_clock import activity_clock
    from .modules.username_permutation import username_permutation
    from .modules.breach_timeline import breach_timeline
    from .modules.corporate_intel import corporate_intel
    from .modules.hackernews_deep import hackernews_deep
    from .modules.bluesky_deep import bluesky_deep
    from .modules.github_commits import github_commits
    from .modules.pkg_author import pkg_author
    from .modules.cms_author import cms_author
    from .modules.leetcode_profile import leetcode_profile
    from .modules.gaming_deep import gaming_deep
    from .modules.academic_search import academic_search
    from .modules.gravatar_osint import gravatar_osint
    from .modules.social_links import social_links
    from .modules.telegram_channel import telegram_channel
    from .modules.appstore_lookup import appstore_lookup
    from .modules.wayback_email import wayback_email
    from .modules.crt_email import crt_email
    from .modules.youtube_deep import youtube_deep
    from .modules.instagram_osint import instagram_osint
    from .modules.tiktok_deep import tiktok_deep
    from .modules.linkedin_public import linkedin_public
    from .modules.email_pattern_gen import email_pattern_gen
    from .modules.spotify_artist import spotify_artist
    from .modules.pinterest_deep import pinterest_deep
    from .modules.twitch_deep import twitch_deep
    from .modules.webmention_search import webmention_search
    from .modules.github_sponsors import github_sponsors
    from .modules.keybase_proofs import keybase_proofs
    from .modules.email_header_analysis import email_header_analysis
    from .modules.gitlab_extended import gitlab_extended
    from .modules.bitbucket_profile import bitbucket_profile
    from .modules.devto_profile import devto_profile
    from .modules.stackoverflow_deep import stackoverflow_deep
    from .modules.medium_profile import medium_profile
    from .modules.product_hunt import product_hunt
    from .modules.npm_extended import npm_extended
    from .modules.instagram_graph import instagram_graph
    from .modules.tumblr_profile import tumblr_profile
    from .modules.quora_profile import quora_profile
    from .modules.github_advanced import github_advanced
    from .modules.google_scholar import google_scholar
    from .modules.snapchat_profile import snapchat_profile
    from .modules.reddit_advanced import reddit_advanced
    from .modules.discord_lookup import discord_lookup
    from .modules.telegram_advanced import telegram_advanced
    from .modules.domain_advanced import domain_advanced
    from .modules.vimeo_profile import vimeo_profile
    from .modules.flickr_profile import flickr_profile
    from .modules.strava_lookup import strava_lookup
    from .modules.chess_profiles import chess_profiles
    from .modules.glassdoor_intel import glassdoor_intel
    from .modules.design_platforms import design_platforms
    from .modules.music_platforms import music_platforms
    from .modules.sports_identity import sports_identity
    from .modules.tryhackme_htb import tryhackme_htb
    from .modules.wellfound_profile import wellfound_profile
    from .modules.github_org_intel import github_org_intel
    from .modules.mastodon_deep import mastodon_deep
    from .modules.huggingface_deep import huggingface_deep
    from .modules.github_pages_intel import github_pages_intel
    from .modules.internet_archive_deep import internet_archive_deep
    from .modules.peerlist_profile import peerlist_profile
    from .modules.email_intel_advanced import email_intel_advanced
    from .modules.pinterest_deep import pinterest_deep
    from .modules.roblox_gaming import roblox_gaming
    from .modules.telegram_username_search import telegram_username_search
    from .modules.domain_emails import domain_emails
    from .modules.linkedin_company import linkedin_company
    from .modules.image_dorks import image_dorks
    from .modules.cashapp_venmo import cashapp_venmo
    from .modules.academia_platforms import academia_platforms
    from .modules.github_contributions import github_contributions
    from .modules.dns_history import dns_history
    from .modules.social_follower_intel import social_follower_intel
    from .modules.phone_intel import phone_intel
    from .modules.substack_ghost import substack_ghost
    from .modules.replit_codepen import replit_codepen
    from .modules.artstation_deviantart import artstation_deviantart
    from .modules.linktree_bio import linktree_bio
    from .modules.calendly_intel import calendly_intel
    from .modules.kick_odysee import kick_odysee
    from .modules.freecodecamp_credly import freecodecamp_credly
    from .modules.ens_web3 import ens_web3
    from .modules.indiehackers_lobsters import indiehackers_lobsters
    from .modules.etsy_gumroad import etsy_gumroad
    from .modules.vk_regional import vk_regional
    from .modules.podcast_rss import podcast_rss
    from .modules.domain_threat_intel import domain_threat_intel
    from .modules.opensea_nft import opensea_nft
    from .modules.people_search import people_search
    from .modules.github_gist_intel import github_gist_intel
    from .modules.url_seed_handler import url_seed_handler
    from .modules.document_dorks import document_dorks
    from .modules.gaming_identity import gaming_identity
    from .modules.music_publishing import music_publishing
    from .modules.whois_deep import whois_deep
    from .modules.email_header_intel import email_header_intel
    from .modules.dating_platforms import dating_platforms
    from .modules.professional_networks import professional_networks
    from .modules.cloud_storage_intel import cloud_storage_intel
    from .modules.cv_resume_intel import cv_resume_intel
    from .modules.ip_geolocation import ip_geolocation
    from .modules.handle_cross_check import handle_cross_check
    from .modules.instagram_deep import instagram_deep
    from .modules.twitter_deep import twitter_deep
    from .modules.github_advanced2 import github_advanced2
    from .modules.ssl_certificate import ssl_certificate
    from .modules.github_deep_search import github_deep_search
    from .modules.telegram_advanced2 import telegram_advanced2
    from .modules.linkedin_intel import linkedin_intel
    from .modules.tiktok_intel import tiktok_intel
    from .modules.youtube_deep import youtube_deep
    from .modules.reddit_deep import reddit_deep
    from .modules.email_provider_intel import email_provider_intel
    from .modules.strava_fitness import strava_fitness
    from .modules.devto_hashnode import devto_hashnode
    from .modules.image_search import image_search
    from .modules.npm_pypi_intel import npm_pypi_intel
    from .modules.pinterest_intel import pinterest_intel
    from .modules.discord_intel import discord_intel
    from .modules.corporate_registry import corporate_registry
    from .modules.geo_intel import geo_intel
    from .modules.email_deep import email_deep
    from .modules.payment_intel import patreon_intel as payment_intel
    from .modules.osint_frameworks import osint_frameworks
    from .modules.mastodon_handle_deep import mastodon_handle_deep
    from .modules.telegram_groups_intel import telegram_groups_intel
    from .modules.github_actions_intel import github_actions_intel
    from .modules.domain_footprint import domain_footprint
    from .modules.email_validation_deep import email_validation_deep
    from .modules.leetcode_codeforces import leetcode_codeforces
    from .modules.github_commits_deep import github_commits_deep
    from .modules.rss_feed_intel import rss_feed_intel
    from .modules.instagram_threads import instagram_threads
    from .modules.email_breach_intel import email_breach_intel
    from .modules.handle_history import handle_history
    from .modules.cv_intel import cv_intel
    from .modules.domain_registration import domain_registration
    from .modules.telegram_bot_intel import telegram_bot_intel
    from .modules.email_account_intel import email_account_intel
    from .modules.github_org_deep import github_org_deep
    from .modules.phone_carrier_intel import phone_carrier_intel
    from .modules.workplace_intel import workplace_intel
    from .modules.apple_developer_intel import apple_developer_intel
    from .modules.internet_identity import internet_identity
    from .modules.github_stars_intel import github_stars_intel
    from .modules.newsletter_intel import newsletter_intel
    from .modules.academic_deep import academic_deep
    from .modules.image_intel import image_intel
    from .modules.domain_subdomain import domain_subdomain
    from .modules.email_header_deep import email_header_deep
    from .modules.social_media_archive import social_media_archive
    from .modules.product_intel import product_intel
    from .modules.forum_intel import forum_intel
    from .modules.dns_pivot import dns_pivot
    from .modules.github_ecosystem import github_ecosystem
    from .modules.breach_intel_deep import breach_intel_deep
    from .modules.url_seed_deep import url_seed_deep
    from .modules.gaming_deep2 import gaming_deep2
    from .modules.music_deep import music_deep
    from .modules.domain_cert import domain_cert
    from .modules.handle_permute import handle_permute
    from .modules.financial_intel import financial_intel
    from .modules.journalist_intel import journalist_intel
    from .modules.osint_aggregator import osint_aggregator
    from .modules.dossier_builder import dossier_builder
    from .modules.dating_deep import dating_deep
    from .modules.telegram_deep2 import telegram_deep2
    from .modules.domain_history import domain_history
    from .modules.llm_enrichment import llm_enrichment
    from .modules.llm_profile_scraper import llm_profile_scraper
    from .modules.llm_profile_extractor import llm_profile_extractor
    from .modules.llm_bio_extractor import llm_bio_extractor
    from .modules.llm_breach_extractor import llm_breach_extractor
    from .modules.people_intel import people_intel
    from .modules.instagram_deep2 import instagram_deep2
    from .modules.tiktok_deep2 import tiktok_deep2
    from .modules.email_domain_intel import email_domain_intel
    from .modules.osint_dorker import osint_dorker
    from .modules.github_social_intel import github_social_intel
    from .modules.twitter_social_intel import twitter_social_intel
    from .modules.reddit_social_intel import reddit_social_intel
    from .modules.linkedin_deep import linkedin_deep
    from .modules.github_email_extractor import github_email_extractor
    from .modules.domain_pivot import domain_pivot
    from .modules.email_permutation_intel import email_permutation_intel
    from .modules.paste_deep import paste_deep
    from .modules.wayback_intel import wayback_intel
    from .modules.github_advanced3 import github_advanced3
    from .modules.fediverse_deep import fediverse_deep
    from .modules.namecheck_deep import namecheck_deep
    from .modules.email_intel_deep import email_intel_deep
    from .modules.people_search_deep import people_search_deep
    from .modules.ip_intel_deep import ip_intel_deep
    from .modules.blog_intel import blog_intel
    from .modules.tech_stack_intel import tech_stack_intel
    from .modules.npm_deep import npm_deep
    from .modules.academic_intel import academic_intel
    from .modules.social_graph_intel import social_graph_intel
    from .modules.osint_frameworks_deep import osint_frameworks_deep
    from .modules.dossier_deep import dossier_deep
    from .modules.image_reverse_intel import image_reverse_intel
    from .modules.handle_cross_intel import handle_cross_intel
    from .modules.telegram_intel_deep import telegram_intel_deep
    from .modules.crunchbase_intel import crunchbase_intel
    from .modules.discord_intel import discord_intel
    from .modules.github_contributions_intel import github_contributions_intel
    from .modules.email_breach_intel import email_breach_intel
    from .modules.youtube_deep import youtube_deep
    from .modules.pinterest_deep import pinterest_deep
    from .modules.domain_deep import domain_deep
    from .modules.twitch_deep import twitch_deep
    from .modules.music_intel import music_intel
    from .modules.gaming_intel import gaming_intel
    from .modules.forum_intel import forum_intel
    from .modules.portfolio_intel import portfolio_intel
    from .modules.osint_aggregator import osint_aggregator
    from .modules.location_intel import location_intel
    from .modules.advertising_intel import advertising_intel
    from .modules.email_provider_intel import email_provider_intel
    from .modules.groq_deep_enrichment import groq_deep_enrichment
    from .modules.certificate_intel import certificate_intel
    from .modules.threat_intel import threat_intel
    from .modules.threat_intel import (
        alienvault_otx_intel, abuseipdb_intel, phishtank_intel,
        google_safe_browsing_intel, virustotal_hash_intel, threatcrowd_intel,
        censys_intel, ipinfo_intel, maxmind_intel,
        ipqualityscore_intel, fraud_labs_intel, apivoid_intel,
        blocklist_de_intel, spamhaus_intel, mxtoolbox_intel,
    )
    from .modules.breach_monitor_intel import (
        dehashed_intel, leakcheck_intel, spycloud_intel,
        hashes_org_intel, breachcompilation_intel, intelx_intel,
        leak_lookup_intel, weleakinfo_intel, snusbase_intel,
        hashibi_intel, breach_directory_intel, ghostproject_intel,
        h8mail_intel, databreach_intel, leakix_intel,
    )
    from .modules.github_deep2 import github_deep2
    from .modules.instagram_deep3 import instagram_deep3
    from .modules.twitter_deep2 import twitter_deep2
    from .modules.name_intel import name_intel
    from .modules.deepweb_intel import deepweb_intel
    from .modules.photo_intel import photo_intel
    from .modules.corporate_intel2 import corporate_intel2
    from .modules.wayback_deep import wayback_deep
    from .modules.github_code_search import github_code_search
    from .modules.email_dns_intel import email_dns_intel
    from .modules.tiktok_deep3 import tiktok_deep3
    from .modules.reddit_deep2 import reddit_deep2
    from .modules.linkedin_deep2 import linkedin_deep2
    from .modules.phone_deep2 import phone_deep2
    from .modules.faceit_intel import faceit_intel
    from .modules.link_aggregator_intel import link_aggregator_intel
    from .modules.newsletter_intel import newsletter_intel
    from .modules.jobboard_intel import jobboard_intel
    from .modules.ip_intel_deep2 import ip_intel_deep2
    from .modules.rss_intel import rss_intel
    from .modules.domain_pivot2 import domain_pivot2
    from .modules.volunteer_intel import volunteer_intel
    from .modules.crypto_intel import crypto_intel
    from .modules.public_records_intel import public_records_intel
    from .modules.academic_network_intel import academic_network_intel
    from .modules.data_broker_deep import data_broker_deep
    from .modules.art_platform_intel import art_platform_intel
    from .modules.travel_intel import travel_intel
    from .modules.music_platform_intel import music_platform_intel
    from .modules.devops_intel import devops_intel
    from .modules.influencer_intel import influencer_intel
    from .modules.fediverse_intel import fediverse_intel
    from .modules.handle_variation_intel import handle_variation_intel
    from .modules.email_account_intel import email_account_intel
    from .modules.gaming_intel import gaming_intel
    from .modules.forum_intel import forum_intel
    from .modules.domain_deep_intel import domain_deep_intel
    from .modules.social_sharing_intel import social_sharing_intel
    from .modules.dating_app_intel import dating_app_intel
    from .modules.professional_intel import professional_intel
    from .modules.location_intel import location_intel
    from .modules.email_provider_intel import email_provider_intel
    from .modules.namecheck_intel import namecheck_intel
    from .modules.newsletter_deep_intel import newsletter_deep_intel
    from .modules.opensource_intel import opensource_intel
    from .modules.social_graph_deep import social_graph_deep
    from .modules.iot_intel import iot_intel
    from .modules.alt_social_intel import (
        alt_social_intel, signal_intel, matrix_org_intel, element_io_intel,
        wire_intel, threema_intel, mewe_intel, minds_intel, gab_intel,
        parler_intel, gettr_intel, truth_social_intel, rumble_profile_intel,
        clouthub_intel, spreely_intel, franksocial_intel,
    )
    from .modules.regional_social_intel import regional_social_intel
    from .modules.hobby_intel import hobby_intel
    from .modules.public_record_deep import public_record_deep
    from .modules.email_forensics import email_forensics
    from .modules.telegram_deep_intel import telegram_deep_intel
    from .modules.instagram_deep4 import instagram_deep4
    from .modules.geospatial_intel import geospatial_intel
    from .modules.crypto_deep_intel import crypto_deep_intel
    from .modules.snapchat_deep_intel import snapchat_deep_intel
    from .modules.medium_deep_intel import medium_deep_intel
    from .modules.youtube_deep_intel import youtube_deep_intel
    from .modules.tiktok_deep4 import tiktok_deep4
    from .modules.pinterest_deep_intel import pinterest_deep_intel
    from .modules.quora_intel import quora_intel
    from .modules.url_intel import url_intel
    from .modules.photo_sharing_intel import photo_sharing_intel
    from .modules.video_platform_intel import video_platform_intel
    from .modules.music_streaming_intel import music_streaming_intel
    from .modules.sports_intel import sports_intel
    from .modules.podcast_intel import podcast_intel
    from .modules.developer_identity_intel import developer_identity_intel
    from .modules.food_intel import food_intel
    from .modules.ecommerce_intel import amazon_seller_intel as ecommerce_intel
    from .modules.education_intel import education_intel
    from .modules.gov_records_intel import gov_records_intel
    from .modules.domain_history_intel import domain_history_intel
    from .modules.financial_intel import financial_intel
    from .modules.healthcare_intel import healthcare_intel
    from .modules.career_intel import career_intel
    from .modules.newsletter_creator_intel import newsletter_creator_intel
    from .modules.review_intel import review_intel
    from .modules.web3_intel import web3_intel
    from .modules.ai_platform_intel import ai_platform_intel
    from .modules.gaming_deep_intel import gaming_deep_intel
    from .modules.community_intel import community_intel
    from .modules.regional_social_intel import regional_social_intel
    from .modules.dating_intel import dating_intel
    from .modules.volunteer_nonprofit_intel import github_sponsors_intel as volunteer_nonprofit_intel
    from .modules.portfolio_intel import portfolio_intel
    from .modules.email_infra_intel import email_infra_intel
    from .modules.linktree_intel import linktree_intel
    from .modules.username_search_intel import username_search_intel
    from .modules.startup_intel import startup_intel
    from .modules.public_exposure_intel import public_exposure_intel
    from .modules.ip_deep_intel import ip_deep_intel
    from .modules.paste_intel import paste_intel
    from .modules.art_design_intel import art_design_intel
    from .modules.journalism_media_intel import journalism_media_intel
    from .modules.fitness_intel import fitness_intel
    from .modules.travel_intel import travel_intel
    from .modules.qa_forum_intel import qa_forum_intel
    from .modules.livestream_intel import livestream_intel
    from .modules.legal_intel import legal_intel
    from .modules.music_artist_intel import spotify_artist_deep_intel as music_artist_intel
    from .modules.photo_meta_intel import photo_meta_intel
    from .modules.political_intel import political_intel
    from .modules.software_registry_intel import software_registry_intel
    from .modules.certification_intel import certification_intel
    from .modules.finance_trading_intel import finance_trading_intel
    from .modules.federated_intel import federated_intel
    from .modules.micro_blogging_intel import micro_blogging_intel
    from .modules.devops_intel import devops_intel
    from .modules.encyclopedia_intel import encyclopedia_intel
    from .modules.media_aggregation_intel import media_aggregation_intel
    from .modules.podcast_intel import podcast_intel
    from .modules.marketplace_intel import marketplace_intel
    from .modules.academic_intel import academic_intel
    from .modules.sports_intel import sports_intel
    from .modules.food_recipe_intel import food_recipe_intel
    from .modules.gov_records_intel import gov_records_intel
    from .modules.people_search_intel import people_search_intel
    from .modules.phone_deep_intel import numverify_intel as phone_deep_intel
    from .modules.people_search_intel import people_search_intel
    from .modules.link_aggregator_deep_intel import link_aggregator_deep_intel
    from .modules.exposure_aggregator_intel import exposure_aggregator_intel
    from .modules.photo_platform_intel import photo_platform_intel
    from .modules.writing_blogging_intel import writing_blogging_intel
    from .modules.gaming_platform_intel import gaming_platform_intel
    from .modules.professional_network_intel import professional_network_intel
    from .modules.domain_deep_intel import domain_deep_intel
    from .modules.email_deep_pivot_intel import email_deep_pivot_intel
    from .modules.handle_cross_platform_intel import handle_cross_platform_intel
    from .modules.app_developer_intel import app_developer_intel
    from .modules.social_activism_intel import social_activism_intel
    from .modules.startup_ecosystem_intel import startup_ecosystem_intel
    from .modules.health_wellness_intel import health_wellness_intel
    from .modules.document_intel import document_intel
    from .modules.regional_platform_intel import regional_platform_intel
    from .modules.creator_economy_intel import creator_economy_intel
    from .modules.newsletter_platform_intel import newsletter_platform_intel
    from .modules.dating_social_intel import bumble_social_intel as dating_social_intel
    from .modules.ecommerce_seller_intel import ecommerce_seller_intel
    from .modules.finance_intel import finance_intel
    from .modules.art_creative_intel import art_creative_intel
    from .modules.real_estate_intel import zillow_intel as real_estate_intel
    from .modules.legal_public_intel import legal_public_intel
    from .modules.travel_location_intel import tripadvisor_profile_intel as travel_location_intel
    from .modules.finance_crypto_intel import finance_crypto_intel
    from .modules.volunteer_nonprofit_intel import github_sponsors_intel as volunteer_nonprofit_intel
    from .modules.music_artist_intel import spotify_artist_deep_intel as music_artist_intel
    from .modules.fitness_sports_intel import fitness_sports_intel
    from .modules.diy_maker_intel import diy_maker_intel
    from .modules.language_learning_intel import busuu_intel as language_learning_intel
    from .modules.architecture_design_intel import architecture_design_intel
    from .modules.parenting_family_intel import parenting_family_intel  # noqa: F811
    from .modules.activist_legal_intel import activist_legal_intel
    from .modules.gaming_esports_intel import gaming_esports_intel
    from .modules.journalism_media_intel import journalism_media_intel
    from .modules.photography_visual_intel import flickr_intel as photography_visual_intel
    from .modules.tech_forum_intel import tech_forum_intel
    from .modules.crowdfunding_intel import crowdfunding_intel
    from .modules.realworld_identity_intel import realworld_identity_intel
    from .modules.video_streaming_intel import video_streaming_intel
    from .modules.dating_app_intel import dating_app_intel
    from .modules.science_research_intel import science_research_intel
    from .modules.political_civic_intel import political_civic_intel
    from .modules.coding_challenge_intel import coding_challenge_intel
    from .modules.homeservices_intel import homeservices_intel
    from .modules.anime_manga_intel import anime_manga_intel
    from .modules.book_reading_intel import book_reading_intel
    from .modules.sports_athlete_intel import sports_athlete_intel
    from .modules.photography_stock_intel import photography_stock_intel
    from .modules.food_culinary_intel import food_culinary_intel
    from .modules.mental_health_intel import betterhelp_intel as mental_health_intel
    from .modules.startup_funding_intel import startup_funding_intel
    from .modules.legal_court_intel import legal_court_intel
    from .modules.gaming_achievement_intel import gaming_achievement_intel
    from .modules.academia_scholar_intel import academia_scholar_intel
    from .modules.podcast_audio_intel import podcast_audio_intel
    from .modules.elearning_course_intel import elearning_course_intel
    from .modules.community_forum_intel import discourse_intel as community_forum_intel
    from .modules.domain_blogger_intel import domain_blogger_intel
    from .modules.art_design_intel import art_design_intel
    from .modules.finance_investing_intel import finance_investing_intel
    from .modules.tech_news_intel import tech_news_intel
    from .modules.open_data_intel import open_data_intel
    from .modules.wellness_fitness_intel import wellness_fitness_intel
    from .modules.music_production_intel import music_production_intel
    from .modules.localized_social_intel import localized_social_intel
    from .modules.professional_cert_intel import professional_cert_intel
    from .modules.gaming_tabletop_intel import gaming_tabletop_intel
    from .modules.genealogy_heritage_intel import genealogy_heritage_intel
    from .modules.maker_tools_intel import maker_tools_intel
    from .modules.collab_project_intel import collab_project_intel
    from .modules.final_sweep_intel import final_sweep_intel
    from .modules.phone_discovery_intel import phone_discovery_intel
    from .modules.phone_lookup_intel import phone_lookup_intel
    from .modules.people_search_intel import people_search_intel
    from .modules.phone_social_intel import phone_social_intel
    from .modules.email_phone_pivot import email_phone_pivot
    from .modules.india_social_intel import india_social_intel
    from .modules.entertainment_tracking_intel import entertainment_tracking_intel
    from .modules.freelance_marketplace_intel import freelance_marketplace_intel
    from .modules.competitive_coding_intel import competitive_coding_intel
    from .modules.speaker_conference_intel import speaker_conference_intel
    from .modules.video_alt_intel import video_alt_intel
    from .modules.japanese_platform_intel import japanese_platform_intel
    from .modules.open_corporate_intel import open_corporate_intel
    from .modules.instagram_deep_intel import instagram_deep_intel
    from .modules.phone_number_intel import phone_number_intel
    from .modules.breach_exposure_intel import breach_exposure_intel
    from .modules.paste_leak_intel import paste_leak_intel
    from .modules.dark_patterns_intel import dark_patterns_intel
    from .modules.social_media_account_check import social_media_account_check
    from .modules.real_identity_pivot import real_identity_pivot
    from .modules.google_dork_intel import google_dork_intel
    from .modules.darkweb_surface_intel import darkweb_surface_intel
    from .modules.mass_account_checker import mass_account_checker
    from .modules.phone_from_email_intel import phone_from_email_intel
    from .modules.social_graph_account_intel import social_graph_account_intel
    from .modules.chess_deep_intel import chess_deep_intel
    from .modules.letterboxd_intel import letterboxd_intel
    from .modules.gig_economy_intel import gig_economy_intel
    from .modules.coding_platform_intel import coding_platform_intel
    from .modules.gravatar_full_intel import gravatar_full_intel
    from .modules.email_account_discovery import email_account_discovery
    from .modules.hibp_breach_intel import hibp_breach_intel
    from .modules.xon_breach_detail import xon_breach_detail
    from .modules.instagram_advanced_intel import instagram_advanced_intel
    from .modules.job_history_intel import job_history_intel
    from .modules.data_broker_intel import pipl_intel as data_broker_intel
    from .modules.google_account_intel import google_account_intel
    from .modules.huggingface_intel import huggingface_intel
    from .modules.india_identity_intel import india_identity_intel
    from .modules.matrix_fediverse_intel import matrix_fediverse_intel
    from .modules.opensea_web3_intel import opensea_web3_intel
    from .modules.peerlist_intel import peerlist_intel
    from .modules.phone_carrier_lookup import phone_carrier_lookup
    from .modules.real_phone_finder import real_phone_finder
    from .modules.replit_intel import replit_intel
    from .modules.wattpad_bookshelf_intel import wattpad_bookshelf_intel
    from .modules.whatsapp_intel import whatsapp_intel
    from .modules.tiktok_advanced_intel import tiktok_advanced_intel
    from .modules.linkedin_name_intel import linkedin_name_intel
    from .modules.goodreads_intel import goodreads_intel
    from .modules.travel_nomad_intel import travel_nomad_intel
    from .modules.music_deep_intel import music_deep_intel
    from .modules.knowledge_sharing_intel import knowledge_sharing_intel
    from .modules.sports_celebrity_intel import (
        espn_athlete_intel, sofascore_intel, transfermarkt_intel,
        sports_reference_intel, nba_intel, fifa_intel,
        chess_com_deep_intel, lichess_deep_intel,
        faceit_deep_intel, op_gg_deep_intel, trackmania_intel,
    )
    from .modules.lifestyle_fashion_intel import (
        pinterest_deep_intel, tumblr_deep_intel, lookbook_deep_intel,
        polyvore_intel, depop_deep_intel, poshmark_deep_intel,
        vinted_deep_intel, sephora_intel, ulta_intel, beautylish_intel,
        stylewe_intel, fashionbeans_intel, coveteur_intel,
        hypebeast_intel, stockx_intel,
    )
    from .modules.gaming_hardware_intel import (
        razer_intel, logitech_intel, corsair_intel, asus_rog_intel,
        nvidia_intel, amd_intel, steelseries_intel, pcmasterrace_intel,
        twitch_intel, discord_lookup_intel,
        xbox_live_intel, psn_intel, nintendo_intel, gog_intel,
    )
    from .modules.security_research_intel import (
        hackerone_intel, bugcrowd_intel, intigriti_intel,
        ctftime_intel, vulnhub_intel, exploit_db_intel,
        shodan_intel, virustotal_intel, snyk_intel,
        securitytrails_intel, pwnedlabs_intel, tryhackme_intel,
        hackthebox_intel, root_me_intel, pwn_college_intel,
    )
    from .modules.government_public_intel import (
        govinfo_intel, opensecrets_intel, fec_intel, congress_intel,
        whitehouse_intel, govtrack_intel, ballot_pedia_intel,
        open_data_intel, uk_parliament_intel, eu_parliament_intel,
        world_bank_intel, transparency_intel, open_corporates_deep_intel,
        sanction_list_intel, integrity_watch_intel,
    )
    from .modules.niche_social_intel import niche_social_intel
    from .modules.ecommerce_seller_deep_intel import ecommerce_seller_deep_intel
    from .modules.portfolio_site_intel import portfolio_site_intel
    from .modules.review_intel_deep import review_intel_deep
    from .modules.speedrun_gaming_intel import speedrun_gaming_intel
    from .modules.crypto_web3_intel import crypto_web3_intel
    from .modules.podcast_host_intel import podcast_host_intel
    from .modules.open_source_intel import open_source_intel
    from .modules.volunteer_nonprofit_intel import github_sponsors_intel as volunteer_nonprofit_intel
    from .modules.location_checkin_intel import location_checkin_intel
    from .modules.gaming_esports_deep_intel import gaming_esports_deep_intel
    from .modules.professional_learning_intel import professional_learning_intel
    from .modules.dev_community_intel import dev_community_intel
    from .modules.art_design_intel import art_design_intel
    from .modules.sports_fitness_intel import sports_fitness_intel
    from .modules.language_learning_intel import busuu_intel as language_learning_intel
    from .modules.crowdfunding_intel import crowdfunding_intel
    from .modules.photography_intel import photography_intel
    from .modules.news_blogging_intel import news_blogging_intel
    from .modules.book_reading_intel import book_reading_intel
    from .modules.food_cooking_intel import allrecipes_intel as food_cooking_intel
    from .modules.dating_social_intel import bumble_social_intel as dating_social_intel
    from .modules.music_production_intel import music_production_intel
    from .modules.video_streaming_intel import video_streaming_intel
    from .modules.academic_research_intel import arxiv_author_intel as academic_research_intel
    from .modules.finance_investing_intel import finance_investing_intel
    from .modules.diy_maker_intel import diy_maker_intel
    from .modules.gaming_platform_intel import gaming_platform_intel
    from .modules.wellness_health_intel import wellness_health_intel
    from .modules.elearning_cert_intel import elearning_cert_intel
    from .modules.regional_social_intel import regional_social_intel
    from .modules.professional_network_intel import professional_network_intel
    from .modules.news_media_intel import news_media_intel
    from .modules.tech_community_intel import hashnode_deep_intel as tech_community_intel
    from .modules.identity_verification_intel import identity_verification_intel
    from .modules.document_sharing_intel import document_sharing_intel
    from .modules.lifestyle_interest_intel import lifestyle_interest_intel
    from .modules.anime_manga_intel import anime_manga_intel
    from .modules.startup_entrepreneur_intel import startup_entrepreneur_intel
    from .modules.political_civic_intel import political_civic_intel
    from .modules.sports_reference_intel import sports_reference_intel
    from .modules.lifestyle_fashion_intel import pinterest_deep_intel as lifestyle_fashion_intel
    from .modules.github_extended_intel import github_extended_intel
    from .modules.travel_booking_intel import travel_booking_intel
    from .modules.volunteer_service_intel import volunteer_service_intel
    from .modules.genealogy_heritage_intel import genealogy_heritage_intel
    from .modules.education_email_intel import education_email_intel
    from .modules.volunteering_intel import volunteering_intel
    from .modules.local_community_intel import local_community_intel
    from .modules.professional_networking_intel import professional_networking_intel
    from .modules.cryptocurrency_intel import cryptocurrency_intel
    from .modules.podcast_platforms_intel import podcast_platforms_intel
    from .modules.political_donation_intel import political_donation_intel
    from .modules.job_posting_intel import job_posting_intel
    from .modules.discord_community_intel import discord_community_intel
    from .modules.email_header_intel import email_header_intel
    from .modules.username_variation_intel import username_variation_intel
    from .modules.newsletter_intel import newsletter_intel
    from .modules.domain_registration_intel import domain_registration_intel
    from .modules.app_store_intel import google_play_intel as app_store_intel
    from .modules.github_org_intel import github_org_intel
    from .modules.npm_package_intel import npm_package_intel
    from .modules.twitter_advanced_intel import twitter_advanced_intel
    from .modules.snapchat_intel import snapchat_intel
    from .modules.pinterest_deep_intel2 import pinterest_deep_intel2
    from .modules.india_identity_intel import india_identity_intel as india_identity_intel_new
    from .modules.pastebin_intel import pastebin_intel
    from .modules.social_proof_intel import social_proof_intel
    from .modules.replit_intel import replit_intel
    from .modules.huggingface_intel import huggingface_intel as huggingface_intel_deep
    from .modules.opensea_web3_intel import opensea_web3_intel
    from .modules.peerlist_intel import peerlist_intel as peerlist_intel_deep
    from .modules.matrix_fediverse_intel import matrix_fediverse_intel
    from .modules.wattpad_bookshelf_intel import wattpad_bookshelf_intel
    from .modules.academic_research_intel import arxiv_author_intel as academic_research_intel
    from .modules.job_history_intel import job_history_intel
    from .modules.username_intelligence import username_intelligence
    from .modules.dehashed_intel import dehashed_intel
    from .modules.intelx_intel import intelx_intel
    from .modules.breachdirectory_intel import breachdirectory_intel
    from .modules.truecaller_intel import truecaller_intel as truecaller_intel_new
    from .modules.sync_me_intel import sync_me_intel
    from .modules.callerid_intel import callerid_intel
    from .modules.pipl_intel import pipl_intel
    from .modules.whitepages_phone_intel import whitepages_phone_intel
    from .modules.glassdoor_deep_intel import glassdoor_deep_intel
    from .modules.crunchbase_person_intel import crunchbase_person_intel
    from .modules.angellist_intel import angellist_intel
    from .modules.naukri_deep_intel import naukri_deep_intel
    from .modules.stackoverflow_deep_intel import stackoverflow_deep_intel
    from .modules.producthunt_intel import producthunt_intel
    from .modules.hashnode_intel import hashnode_intel
    from .modules.dev_to_intel import dev_to_intel
    from .modules.discord_deep_intel import discord_deep_intel
    from .modules.behance_intel import behance_intel
    from .modules.substack_intel import substack_intel
    from .modules.mastodon_intel import mastodon_intel
    from .modules.flickr_intel import flickr_intel
    from .modules.vk_intel import vk_intel
    from .modules.telegram_channel_intel import telegram_channel_intel
    from .modules.chess_gaming_intel import chess_gaming_intel
    from .modules.spotify_deep_intel import spotify_deep_intel
    from .modules.steam_gaming_intel import steam_gaming_intel
    from .modules.strava_intel import strava_intel
    from .modules.yelp_intel import yelp_intel
    from .modules.tripadvisor_intel import tripadvisor_intel
    from .modules.mega_account_check import mega_account_check
    from .modules.darkweb_mention_intel import darkweb_mention_intel
    from .modules.credential_exposure_intel import credential_exposure_intel
    from .modules.paste_full_intel import paste_full_intel
    from .modules.url_proof_enricher import url_proof_enricher
    from .modules.bing_dork_engine import bing_dork_engine
    from .modules.duckduckgo_dork import duckduckgo_dork
    from .modules.google_dork import google_dork
    from .modules.social_dork_deep import social_dork_deep
    from .modules.dorks_aggregator import dorks_aggregator
    # --- New gaming platform arms ---
    from .modules.gaming_platforms_new import (
        riot_games, battle_net, epic_games, ubisoft_connect, gog_galaxy,
        itch_io_deep, faceit_deep, chess_deep, speedrun_com, gamertag_lookup,
    )
    # --- New fitness / health arms ---
    from .modules.fitness_platforms_new import (
        strava_athlete, garmin_connect, mapmyrun, alltrails, polarsteps,
        wikiloc, couchsurfing,
    )
    # --- New entertainment tracking arms ---
    from .modules.entertainment_tracking_new import (
        goodreads, letterboxd, trakt_tv, simkl, myanimelist, tripadvisor_profile,
    )
    # --- New developer registry arms ---
    from .modules.dev_registries_new import (
        cargo_crates, nuget_profile, rubygems, hex_pm, packagist,
    )
    # --- New social platform arms ---
    from .modules.social_platforms_new import (
        producthunt, indiehackers, angel_co, wellfound,
        mastodon_social, bluesky_deep as bluesky_deep_v2, threads_deep,
        bereal_profile, vsco, tumblr_deep, deviantart_deep, artstation_deep,
    )
    # --- New creator economy arms ---
    from .modules.creator_economy_new import (
        behance_deep, dribbble_deep, fiverr_deep, upwork_deep,
        etsy_shop, redbubble, patreon_deep, ko_fi, buymeacoffee,
        gumroad, substack_deep, ghost_blog,
    )
    # --- New music platform arms ---
    from .modules.music_platforms_new import (
        soundcloud_deep, audiomack, jamendo, musescore, bandlab,
    )
    # --- New crypto / NFT arms ---
    from .modules.crypto_nft_new import (
        etherscan_ens, opensea, rarible,
    )
    # --- New regional / fediverse arms ---
    from .modules.regional_social_new import (
        vk_deep, rumble_deep, odysee_deep, kick_deep, minds_deep, mewe_deep,
        diaspora_deep, pixelfed_deep, peertube_deep, lemmy_deep, kbin_deep,
    )
    # --- New dating platform arms ---
    from .modules.dating_platforms_new import (
        okcupid_deep, zoosk_deep, plenty_of_fish, match_deep,
    )
    # --- New food / lifestyle arms ---
    from .modules.food_lifestyle_new import (
        yelp_deep, untappd_deep, vivino_deep, ratebeer_deep, strava_club,
    )
    # --- New professional platform arms ---
    from .modules.professional_platforms_new import (
        xing_profile, researchgate_deep, academia_edu,
        speakerdeck_deep, sessionize_deep, slideshare_deep,
        about_me_deep, gravatar_profile,
    )
    # --- New 70-arm batch imports ---
    from .modules.developer_package_registries import (
        crates_io_deep, nuget_gallery, rubygems_deep, hex_packages,
        maven_central, conda_forge, pub_dev,
    )
    from .modules.education_platforms import (
        coursera_profile, edx_profile, udemy_profile, khan_academy,
        duolingo_profile, codecademy_profile, codewars_profile,
        exercism_profile, brilliant_org, pluralsight_profile,
    )
    from .modules.crypto_blockchain import (
        opensea_profile, rarible_user, foundation_app, zora_profile,
        lens_protocol, farcaster_profile, coinmarketcap_user,
        etherscan_ens as etherscan_ens_new,
    )
    from .modules.art_creative_platforms import (
        artfol_profile, cara_app, newgrounds_user, inkblot_art,
        redbubble_deep, society6_shop, zazzle_shop, spreadshirt,
    )
    from .modules.professional_networks_deep import (
        toptal_profile, hired_profile, contra_profile, malt_profile,
        coroflot_profile, designhill_designer,
    )
    from .modules.gaming_tracker_platforms import (
        ign_user, gamespot_user, destructoid_user, backloggd,
        howlongtobeat, giantbomb_user, raptr_profile, exophase,
        psn_profiles_deep, truetrophies, trueachievements, retroachievements,
    )
    from .modules.music_audio_deep import (
        setlist_fm, discogs_profile, rateyourmusic, musicbrainz_user,
        allmusic_artist, genius_user,
    )
    from .modules.local_places_intel import (
        yelp_user, foursquare_user, zomato_user, tripadvisor_member, airbnb_user,
    )
    from .modules.misc_link_platforms import (
        about_me_profile, linktree_deep, taplink, carrd_site,
        notion_public, bio_link, beacons_ai, milkshake_app,
    )
    # --- New job board arms ---
    from .modules.job_boards_intel import (
        indeed_profile, ziprecruiter_profile, careerbuilder_profile,
        monster_profile, dice_profile, simplyhired_profile, lemon_io_profile,
        braintrust_profile, gun_io_profile, remoteok_profile,
        weworkremotely_profile, flexjobs_profile, powertofly_profile,
        authentic_jobs_profile, jooble_profile,
    )
    # --- New freelance platform arms ---
    from .modules.freelance_platforms_intel import (
        freelancer_com_profile, designcrowd_profile, themeforest_profile,
        creativemarket_profile, microverse_profile, workingnotworking_profile,
        codecanyon_profile, graphicriver_profile, envato_elements_profile,
        solidgigs_profile, truelancer_profile, hirable_profile,
    )
    # --- Sports analytics, maker/DIY, tabletop gaming, automotive arms ---
    from .modules.maker_diy_intel import maker_diy_intel
    from .modules.tabletop_gaming_intel import tabletop_gaming_intel
    from .modules.car_automotive_intel import car_automotive_intel
    # --- Journalism / news CMS arms (journalism_news_intel.py) ---
    from .modules.journalism_news_intel import (
        wordpress_author_intel, blogger_profile_intel, typepad_intel,
        tumblr_news_intel, squarespace_intel, weebly_intel, wix_intel,
        wordpress_org_intel, drupal_org_intel, joomla_ext_intel,
    )
    # --- Podcast platform additions (podcast_platforms_intel.py) ---
    from .modules.podcast_platforms_intel import (
        listennotes_intel, podbean_intel, buzzsprout_intel,
        transistor_fm_intel, simplecast_intel, podomatic_intel,
    )
    # --- Newsletter platform additions (newsletter_intel.py) ---
    from .modules.newsletter_intel import (
        ghost_newsletter_intel, revue_newsletter_intel, beehiiv_at_intel,
        convertkit_creator_intel, mailchimp_archive_intel, constantcontact_intel,
    )
    # --- Media / press arms (media_press_intel.py) ---
    from .modules.media_press_intel import (
        medium_pub_intel, muck_rack_intel, journalism_co_uk_intel,
        columbia_jr_intel, the_intercept_intel, vice_author_intel,
        buzzfeed_author_intel, vox_author_intel, verge_author_intel,
        techcrunch_author_intel,
    )
    # --- archive_web_intel.py: 15 web archive & corporate registry arms ---
    from .modules.archive_web_intel import (
        wayback_machine_intel, wayback_snapshots_intel, archive_today_intel,
        cachedview_intel, timetravel_mementos_intel, googlecache_intel,
        archive_org_account_intel, opencorporates_intel, northdata_intel,
        corpwatch_intel, bbb_intel, yelp_biz_intel,
        google_my_business_intel, foursquare_venue_intel, tripadvisor_biz_intel,
    )
    # --- opsec_exposure_intel.py: 15 OPSEC / digital exposure arms ---
    from .modules.opsec_exposure_intel import (
        google_footprint_intel, bing_footprint_intel, duckduckgo_footprint_intel,
        web_mentions_intel, pastebin_search_intel, scribd_intel,
        slideshare_deep_intel, google_docs_intel, dropbox_intel,
        box_intel, onedrive_intel, gist_search_intel,
        codepen_intel, jsfiddle_intel, repl_it_intel,
    )
    # --- google_workspace_intel.py: 15 Google ecosystem arms ---
    from .modules.google_workspace_intel import (
        google_plus_intel, google_scholar_intel, youtube_channel_intel,
        google_maps_intel, google_play_deep, gmail_check_intel,
        google_calendar_intel, google_sites_intel, blogger_intel,
        google_groups_intel, picasa_intel, google_classroom_intel,
        google_meet_intel, google_drive_intel, google_myactivity_intel,
    )
    # --- influencer_analytics_intel.py: 15 influencer analytics arms ---
    from .modules.influencer_analytics_intel import (
        socialblade_intel, socialblade_twitter_intel, socialblade_instagram_intel,
        socialblade_tiktok_intel, hypeauditor_intel, not_just_analytics_intel,
        influencermarketinghub_intel, klear_intel, traackr_intel, modash_intel,
        phlanx_intel, followerwonk_intel, tweetreach_intel, mention_intel, brand24_intel,
    )
    # --- content_creator_intel.py: 15 content creator arms ---
    from .modules.content_creator_intel import (
        creator_economy_intel as creator_economy_intel_v2,
        gumroad_intel as gumroad_intel_v2,
        stan_store_intel, fourthwall_intel, whop_intel, circle_so_intel,
        kajabi_intel, teachable_intel, thinkific_intel, podia_intel,
        mighty_networks_intel, discourse_intel,
        substack_deep_intel, ghost_deep_intel, beehiiv_deep_intel,
    )
    # --- sports_esports_intel.py: 15 sports and esports arms ---
    from .modules.sports_esports_intel import (
        mlb_intel, nfl_intel, nba_intel, espn_intel,
        sofascore_intel, whoscored_intel, transfermarkt_intel, sportsreference_intel,
        liquipedia_intel, vlr_gg_intel, hltv_intel,
        aoeelo_intel, chess_speed_intel, esportsearnings_intel, gamersrdy_intel,
    )
    # --- indian_platforms_intel.py: 15 India-specific platform arms ---
    from .modules.indian_platforms_intel import (
        moj_intel, josh_intel, sharechat_intel, koo_intel,
        naukri_intel, shine_intel, acres_99_intel, magicbricks_intel,
        flipkart_profile_intel, meesho_intel, snapdeal_intel,
        zomato_profile_intel, swiggy_intel, paytm_intel, phonepe_intel,
    )
    # --- chinese_platforms_intel.py: 15 Chinese/Asian platform arms ---
    from .modules.chinese_platforms_intel import (
        weibo_deep_intel, wechat_intel, bilibili_intel, douyin_intel,
        zhihu_intel, tiktok_global_intel, xhs_intel, kuaishou_intel,
        line_deep_intel, kakao_intel, naver_blog_intel, naver_cafe_intel,
        cyworld_intel, twitter_jp_intel, mixi_intel,
    )
    # --- russian_platforms_intel.py: 15 Russian/Eastern European platform arms ---
    from .modules.russian_platforms_intel import (
        vk_deep_intel, ok_ru_deep_intel, telegram_public_intel,
        yandex_map_intel, habr_intel, pikabu_intel, livejournal_intel,
        myspace_russia_intel, mail_ru_intel, zveronline_intel,
        avito_intel, cian_intel, hh_ru_intel, superjob_intel,
        linkedin_russia_intel,
    )
    # --- food_beverage_intel.py: 15 food/beverage arms ---
    from .modules.food_beverage_intel import (
        yelp_profile_intel, zomato_intel, opentable_intel,
        allrecipes_intel, food52_intel, seriouseats_intel,
        epicurious_intel, cookpad_intel, tasting_table_intel,
        untappd_intel, beeradvocate_intel, ratebeer_intel,
        vivino_intel, delish_intel, kitchn_intel,
    )
    # --- pet_animal_intel.py: 15 pet/animal/veterinary arms ---
    from .modules.pet_animal_intel import (
        petfinder_intel, dogster_intel, catster_intel, purina_intel, vetstreet_intel,
        petmd_intel, iheartcats_intel, iheartdogs_intel, barkpost_intel, rover_intel,
        wag_intel, birdwatchingdaily_intel, xeno_canto_intel, ebird_intel, inaturalist_deep_intel,
    )
    # --- fitness_sport_tracking_intel.py: 15 fitness/sport arms ---
    from .modules.fitness_sport_tracking_intel import (
        runkeeper_intel, mapmyfitness_intel, nike_run_club_intel,
        adidas_running_intel, garmin_connect_deep_intel, polar_flow_intel,
        wahoo_intel, sports_tracker_intel, endomondo_intel,
        fitbit_deep_intel, whoop_intel, oura_ring_intel,
        eight_sleep_intel, noom_intel, myfitnesspal_deep_intel,
    )
    # --- genealogy_ancestry_intel.py: 15 genealogy/ancestry arms ---
    from .modules.genealogy_ancestry_intel import (
        ancestry_intel, findagrave_intel, familysearch_intel,
        geni_intel, wikitree_intel, myheritage_intel,
        werelate_intel, fold3_intel, newspapers_com_intel,
        archives_gov_intel, chronicling_america_intel,
        gramps_intel, irishgenealogy_intel, geneanet_intel,
        rootsweb_intel,
    )
    # --- dating_niche_intel.py: 15 dating/social/niche platform arms ---
    from .modules.dating_niche_intel import (
        tinder_intel, hinge_intel, bumble_deep_intel,
        okcupid_intel, plenty_of_fish_intel, grindr_intel,
        scruff_intel, her_app_intel, badoo_intel,
        meetic_intel, match_intel, zoosk_intel,
        coffee_meets_bagel_intel as coffee_meets_bagel_niche_intel,
        eharmony_intel, lovoo_intel,
    )
    # --- latin_american_intel.py: 15 LATAM/Spanish/Portuguese/global platform arms ---
    from .modules.latin_american_intel import (
        mercadolibre_intel, rappi_intel, cornershop_intel,
        olx_intel, enjoei_intel, elo7_intel,
        ciao_intel, taringa_intel, letras_intel,
        ifunny_intel, amino_intel, wattpad_intel,
        deviantart_intel, twitter_latam_intel, linkedin_latam_intel,
    )
    # --- environment_sustainability_intel.py: 15 environment/sustainability arms ---
    from .modules.environment_sustainability_intel import (
        inat_intel, ebirdlist_intel, alltrails_deep_intel,
        strava_deep_intel, peakbagger_intel, summitpost_intel,
        mountainproject_intel, cragconnect_intel,
        wildernessconnect_intel, globalforestwatch_intel,
        carbonfootprint_intel, replanet_intel,
        climatecolab_intel, greenpeace_intel, treesforall_intel,
    )
    # --- academic_publisher_intel.py: 15 academic publisher / research database arms ---
    from .modules.academic_publisher_intel import (
        ssrn_intel, zenodo_intel, figshare_intel, dryad_intel,
        osf_io_intel, academia_edu_intel, mendeley_intel, zotero_intel,
        pubpeer_intel, researchgate_deep_intel, loop_frontiers_intel,
        nih_reporter_intel, springer_intel, wiley_intel, plos_intel,
    )
    from .modules.digital_nomad_remote_intel import (
        nomadlist_intel, remote_ok_intel, toptal_deep_intel,
        malt_intel, contra_intel,
        codementor_intel, reedsy_intel, twine_intel, bark_intel,
        taskrabbit_intel, gigsalad_intel, alignable_intel,
        proofhub_intel, superpeer_intel,
    )
    from .modules.digital_nomad_remote_intel import designs99_intel
    from .modules.devops_infrastructure_intel import (
        docker_hub_intel, hashicorp_intel, kubernetes_intel,
        grafana_intel, jenkins_intel, elastic_intel,
        atlassian_intel, jfrog_intel, cloudflare_community_deep_intel,
        mongo_intel, redis_intel, cypress_intel,
        sentry_intel, postman_community_intel,
    )
    from .modules.music_audio_deep_intel import (
        bandcamp_deep_intel, reverbnation_intel, audiomack_intel,
        soundclick_intel, last_fm_deep_intel, genius_intel,
        musixmatch_intel, setlist_fm_intel, discogs_intel,
        rateyourmusic_intel, soundtrap_intel, splice_intel,
        looperman_intel, gigsalad_music_intel,
    )
    from .modules.data_science_intel import (
        kaggle_intel, huggingface_intel, paperswithcode_intel, wandb_intel,
        roboflow_intel, colab_intel, datahub_intel, data_world_intel,
        mode_analytics_intel, hex_intel, deepnote_intel, observable_intel,
        neptune_ai_intel, mlflow_intel, towards_data_science_intel,
    )
    from .modules.fashion_beauty_intel import (
        lookbook_intel, chicisimo_intel, fashionista_intel, vogue_intel,
        harpers_bazaar_intel, elle_intel, refinery29_intel, net_a_porter_intel,
        hypebeast_intel, hypebae_intel, highsnobiety_intel, complex_intel,
        depop_intel, poshmark_intel, thredup_intel,
    )
    from .modules.decentralized_social_intel import (
        signal_intel, matrix_org_intel, element_io_intel, wire_intel, threema_intel,
        minds_intel, gettr_intel, truth_social_intel, rumble_profile_intel, clouthub_intel,
        spreely_intel, franksocial_intel, mewe_intel, gab_intel, parler_intel,
    )
    from .modules.sports_analytics_intel import (
        fivethirtyeight_intel, the_athletic_intel, bleacher_report_intel,
        sports_reference_intel, basketball_ref_intel, pro_football_ref_intel,
        baseball_ref_intel, hockey_ref_intel, fbref_intel,
        understat_intel, sofascore_intel, whoscored_intel, transfermarkt_intel,
    )
    from .modules.medical_health_intel import (
        healthgrades_intel, zocdoc_intel, doximity_intel, ratemds_intel,
        vitals_intel, webmd_intel, patients_like_me_intel, iherb_intel,
        examine_intel, practo_intel, medscape_intel, allnurses_intel,
        pharmacy_intel,
    )
    from .modules.real_estate_intel import (
        zillow_intel, trulia_intel, realtor_com_intel, redfin_intel,
        apartments_intel, loopnet_intel, costar_intel, biggerpockets_intel,
        curbed_intel, point2homes_intel, rightmove_intel, zoopla_intel,
        domain_com_au_intel,
    )
    from .modules.tech_media_intel import (
        techcrunch_intel, the_verge_intel, wired_intel, ars_technica_intel,
        engadget_intel, gizmodo_intel, mit_tech_review_intel, zdnet_intel,
        computerworld_intel, infoworld_intel, ieee_spectrum_intel,
        science_daily_intel, new_scientist_intel,
    )
    from .modules.fintech_analyst_intel import (
        seeking_alpha_intel, motley_fool_intel, investopedia_intel,
        tradingview_deep_intel, stocktwits_intel, marketwatch_intel,
        coingecko_deep_intel, coinmarketcap_intel, messari_intel,
        morning_star_intel, bloomberg_intel, forbes_intel, yahoo_finance_intel,
    )
    from .modules.photography_art_intel import (
        vsco_deep_intel, unsplash_deep_intel, pexels_intel, pixabay_intel,
        artstation_deep_intel, behance_deep_intel, society6_intel,
        redbubble_intel, teepublic_intel, threadless_intel,
        shutterstock_deep_intel, adobe_stock_intel, canva_intel, envato_intel,
    )
    from .modules.esports_gaming_deep_intel import (
        vlr_gg_intel, aoe_nexus_intel, leagueofgraphs_intel,
        dotabuff_intel, stratz_intel, aligulac_intel,
        trackmania_exchange_intel, rocket_league_intel, apex_tracker_intel,
        overwatch_intel, warzone_intel, escape_from_tarkov_intel,
        minecraft_intel, roblox_intel,
    )
    from .modules.automotive_intel import (
        edmunds_intel, cars_com_intel, autotrader_intel,
        motorsport_intel, f1_fantasy_intel, bimmerpost_intel,
        ford_forum_intel, miata_net_intel, caranddriver_intel,
        topgear_intel, jalopnik_intel, hemmings_intel,
        bring_a_trailer_intel, rennlist_intel,
    )
    # --- health_fitness_intel.py: 15 health/nutrition/fitness tracking arms ---
    from .modules.health_fitness_intel import (
        myfitnesspal_intel, cronometer_intel, loseit_intel,
        fitbit_intel, garmin_connect_intel, polar_intel,
        wahoo_intel, trainerroad_intel, zwift_intel,
        peloton_intel, crossfit_intel, wodify_intel,
        runkeeper_intel, mapmyfitness_intel, strava_intel_deep,
    )
    from .modules.local_business_intel import (
        yelp_deep_intel, google_maps_intel, tripadvisor_deep_intel,
        angi_intel, homeadvisor_intel, thumbtack_intel,
        houzz_deep_intel, hipages_intel, bark_deep_intel,
        checkatrade_intel, rated_people_intel, bidvine_intel,
        yellow_pages_intel, bbb_deep_intel, manta_intel,
    )
    # --- creator_economy_intel.py: 15 bio-link / creator economy arms ---
    from .modules.creator_economy_intel import (
        gumroad_deep_intel,
        stan_store_intel as stan_store_intel_v2,
        linktree_deep_profile_intel,
        beacons_deep_intel,
        later_intel,
        lnk_bio_intel,
        bio_link_deep_intel,
        tap_bio_intel,
        milkshake_intel as milkshake_creator_intel,
        carrd_deep_intel,
        about_me_deep_intel,
        flavors_intel,
        fold_io_intel,
        typedream_intel,
        universe_intel,
    )
    # --- spiritual_wellness_intel.py: 15 spiritual/wellness/crowdfunding arms ---
    from .modules.spiritual_wellness_intel import (
        insight_timer_deep_intel, headspace_community_intel,
        calm_intel_deep, mindbodyonline_intel, yoga_journal_intel,
        gaia_intel, eckharttv_intel, chopra_intel,
        sound_cloud_spiritual, patreon_spiritual,
        ko_fi_intel, donorbox_intel, gofundme_intel,
        open_collective_intel, change_org_intel,
    )
    # --- travel_adventure_intel.py: 15 travel/adventure/tourism platform arms ---
    from .modules.travel_adventure_intel import (
        iata_intel, couchsurfing_intel, warmshowers_intel,
        travelfish_intel, lonely_planet_intel, roughguides_intel,
        matador_intel, travel_blog_intel, globalgrind_travel_intel,
        thorn_tree_intel, world_nomads_intel, kayak_intel,
        hostelworld_intel, booking_com_intel, wikivoyage_intel,
    )
    # --- blockchain_web3_intel.py: 15 blockchain/Web3/crypto/DeFi arms ---
    from .modules.blockchain_web3_intel import (
        etherscan_intel, opensea_intel, rarible_intel,
        foundation_intel, superrare_intel, nifty_gateway_intel,
        zora_intel, lens_intel, mirror_xyz_intel,
        paragraph_xyz_intel, gitcoin_intel, dework_intel,
        coordinape_intel, guild_xyz_intel, snapshot_intel,
    )
    # --- education_deep_intel.py: 15 education/learning/certification platform arms ---
    from .modules.education_deep_intel import (
        udemy_intel, coursera_intel_deep, edx_intel,
        pluralsight_intel, skillshare_intel, khan_academy_intel,
        codecademy_intel, treehouse_intel, freeCodeCamp_intel,
        sololearn_intel, brilliant_intel, quizlet_intel,
        open_university_intel, futurelearn_intel, credly_intel,
    )
    # --- podcast_media_intel.py: 15 podcast/video/audio media arms ---
    from .modules.podcast_media_intel import (
        anchor_fm_intel, buzzsprout_intel, spreaker_intel,
        transistorfm_intel, castos_intel, captivate_intel,
        libsyn_intel, podchaser_intel, listen_notes_intel,
        podcast_index_intel, vimeo_deep_intel, dailymotion_intel,
        rumble_intel, odysee_intel, bitchute_intel,
    )
    # --- east_asian_intel.py: 15 Japanese/Korean/Chinese platform arms ---
    from .modules.east_asian_intel import (
        niconico_intel, pixiv_intel, booth_pm_intel,
        fantia_intel, skeb_intel, marshmallow_qa_intel,
        naver_intel, kakao_story_intel, weibo_cn_intel,
        zhihu_cn_intel, bilibili_space_intel, douyin_user_intel,
        vtuber_wiki_intel, twitter_ja_intel, line_at_intel,
    )
    # --- book_author_intel.py: 13 book/author/fiction platform arms ---
    from .modules.book_author_intel import (
        goodreads_deep_intel, librarything_intel, leafmarks_intel,
        wattpad_deep_intel, royal_road_intel, fanfiction_net_intel,
        archiveofourown_intel, inkitt_intel, tapas_intel,
        webtoons_intel, amazon_author_intel, smashwords_intel,
        draft2digital_intel,
    )
    # --- outdoor_adventure_intel.py: 15 outdoor/climbing/hiking/skiing arms ---
    from .modules.outdoor_adventure_intel import (
        mountain_project_intel, theCrag_intel, summit_post_intel,
        peakbagger_deep_intel, hikr_org_intel, gaiagps_intel,
        outdooractive_intel, trailhead_intel, backcountry_intel,
        rei_intel, bivouac_intel, snowbrains_intel,
        powder_intel, surfline_intel, gripped_intel,
    )
        # --- professional_niche_intel.py: 15 niche professional networking arms ---
    from .modules.professional_niche_intel import (
        xing_intel, viadeo_intel, alignable_deep_intel,
        bark_deep_intel,  # noqa: F811
        experts_exchange_intel, codeproject_intel,
        dzone_intel, infoq_intel, techrepublic_intel,
        smashing_magazine_intel, css_tricks_intel, uxdesign_intel,
        product_hunt_deep_intel, indie_hackers_intel, betalist_intel,
    )
    # --- legal_professional_intel.py: 15 legal/court/professional licensing arms ---
    from .modules.legal_professional_intel import (
        avvo_intel, martindale_intel, findlaw_intel,
        justia_intel, law_com_intel, above_law_intel,
        lexology_intel, courtlistener_intel, recap_intel,
        casetext_intel, patent_full_intel, trademark_intel,
        open_secrets_pac_intel, npi_intel, license_intel,
    )
    # --- nonprofit_activism_intel.py: 15 nonprofit/activism/charity arms ---
    from .modules.nonprofit_activism_intel import (
        idealist_intel, volunteermatch_intel, globalgiving_intel,
        crowdrise_intel, justgiving_intel, virgin_money_giving_intel,
        razoo_intel, rally_intel, causes_intel, actblue_intel,
        fundly_intel, mightycause_intel, charity_navigator_intel,
        guidestar_intel, causeiq_intel,
    )
    # --- indian_subcontinent_intel.py: 15 Indian/South Asian platform arms ---
    from .modules.indian_subcontinent_intel import (
        sharechat_intel, moj_intel, chingari_intel,
        roposo_intel, koo_intel, naukri_intel,
        shine_intel, internshala_intel, iimjobs_intel,
        glassdoor_india_intel, indiamart_intel, quora_india_intel,
        scroll_in_intel, the_wire_intel, ndtv_intel,
    )
    # --- russian_easteurope_intel.py: 15 Russian/Eastern European platform arms ---
    from .modules.russian_easteurope_intel import (
        vk_intel, ok_ru_deep_intel, mail_ru_intel, yandex_zen_intel,
        habr_intel, pikabu_intel, dtf_intel, vc_ru_intel,
        spark_ru_intel, freelancehunt_intel, work_ua_intel, dou_ua_intel,
        djinni_intel, robota_ua_intel, telegram_intel,
    )
    # --- southeast_asian_intel.py: 15 Southeast Asian platform arms ---
    from .modules.southeast_asian_intel import (
        tokopedia_intel, bukalapak_intel, shopee_intel,
        lazada_intel, carousell_intel, kaskus_intel,
        loket_intel, grab_intel, foodpanda_intel,
        mudah_intel, iproperty_intel, pantip_intel,
        wongnai_intel, tiki_vn_intel, sendo_intel,
    )
    # --- african_middleeast_intel.py: 15 African/Middle Eastern platform arms ---
    from .modules.african_middleeast_intel import (
        ok_ru_intel, nairaland_intel, jiji_intel, jumia_intel, konga_intel,
        olx_nigeria_intel, bayt_intel, naukrigulf_intel, wuzzuf_intel,
        waseet_intel, dubizzle_intel, souq_intel,
    )
    # --- productivity_tools_intel.py: 15 productivity/SaaS platform arms ---
    from .modules.productivity_tools_intel import (
        notion_intel, airtable_intel, monday_intel, asana_intel,
        basecamp_intel, trello_intel, zapier_intel, hubspot_intel,
        salesforce_intel, zendesk_intel, freshdesk_intel, intercom_intel,
        clickup_intel, typeform_intel, pipedrive_intel,
    )
    # --- film_entertainment_intel.py: 15 film/TV/anime/entertainment arms ---
    from .modules.film_entertainment_intel import (
        imdb_intel, letterboxd_intel, icheckmovies_intel,
        filmaffinity_intel, trakt_tv_intel, simkl_intel,
        animeplanet_intel, myanimelist_intel, anilist_intel,
        anidb_intel, kitsu_intel, criticker_intel,
        metacritic_intel, rotten_tomatoes_intel, fandango_intel,
    )
    # --- tabletop_rpg_intel.py: 15 tabletop RPG/board game/miniature wargaming arms ---
    from .modules.tabletop_rpg_intel import (
        bgg_intel, rpggeek_intel, dnd_beyond_intel, roll20_intel, foundry_intel,
        fantasy_grounds_intel, dmsguild_intel, drivethrurpg_intel, warhammerworld_intel,
        bolter_intel, dakkadakka_intel, tga_intel, reddit_rpg_intel,
        critical_role_intel, nerdist_intel,
    )
    from .modules.motorsport_sim_intel import (
        iracingsim_intel, rf2_intel, assetto_corsa_intel,
        motorsport_games_intel, dirt_rally_intel, gran_turismo_intel,
        forza_intel, nascar_intel, indycar_intel, f1_forum_intel,
        autosport_intel, speedhive_intel, pitskill_intel,
        simresults_intel, traxion_intel,
    )
    # --- video_creator_intel.py: 15 video creator/YouTube/streaming arms ---
    from .modules.video_creator_intel import (
        # youtube_deep_intel already registered from youtube_deep_intel.py
        vimeo_creator_intel, dailymotion_deep_intel,
        streamlabs_intel, streamelements_intel, clips_intel,
        medal_intel, outplayed_intel, nimo_intel,
        bigo_intel, trovo_intel, caffeine_intel,
        theta_intel, coil_intel, radiopublic_intel,
    )
    # --- photo_sharing_intel.py: 15 photo sharing/photography community arms ---
    from .modules.photo_sharing_intel import (
        fivehundredpx_intel, flickr_deep_intel, smugmug_intel,
        zenfolio_intel, photo_net_intel, onex_intel, gurushots_intel,
        lomography_intel, dpreview_intel, photographytalk_intel,
        digitalrev_intel, pixelz_intel, gopro_intel, dji_intel, natgeo_intel,
    )
    # --- polyglot_language_intel.py: 15 language learning/polyglot community arms ---
    from .modules.polyglot_language_intel import (
        italki_intel, tandem_intel, hellotalk_intel, speaky_intel, lang8_intel,
        lernu_intel, esperanto_intel, clozemaster_intel, anki_intel, memrise_intel,
        rosetta_stone_intel, babbel_intel, forvo_intel, omniglot_intel, fluentin3months_intel,
    )
    # --- crypto_social_intel.py: 15 crypto/DeFi/Web3 arms ---
    from .modules.crypto_social_intel import (
        binance_intel, coinbase_intel, kraken_intel, bitfinex_intel, kucoin_intel,
        crypto_twitter_intel, debank_intel, zerion_intel, nansen_intel, dune_intel,
        flipside_intel, crypto_com_intel, huobi_intel, bybit_intel, okx_intel,
    )
    # --- hr_recruiting_intel.py: 15 HR/recruiting/talent/job platform arms ---
    from .modules.hr_recruiting_intel import (
        toptal_intel, indeed_profile_intel, hired_intel, angel_list_intel, dice_intel,
        monster_intel, ziprecruiter_intel, glassdoor_profile_intel, linkedin_recruiter_intel,
        behance_work_intel, portfolio_box_intel, coroflot_intel, creativepool_intel,
        carbonmade_intel, about_me_intel,
    )
    from .modules.music_dj_intel import (
        discogs_deep_intel, rateyourmusic_intel, soundcloud_deep_intel,
        bandcamp_deep_intel, last_fm_deep_intel, mixcloud_intel, audiomack_intel,
        reverbnation_intel, djtechtools_intel, resident_advisor_intel,
        traxsource_intel, beatport_intel, splice_intel, landr_intel, soundbetter_intel,
    )
    # --- genealogy_dna_intel.py: 15 genealogy/ancestry/DNA arms ---
    from .modules.genealogy_dna_intel import (
        ancestry_intel, findagrave_intel, wikitree_intel, familysearch_intel,
        geni_intel, myheritage_intel, werelate_intel, billiongraves_intel,
        geneanet_intel, gramps_intel, chronicling_intel, fold3_intel,
        newspapers_intel, archives_intel, familyecho_intel,
    )
    from .modules.european_social_intel import (
        xing_intel, viadeo_intel, skyrock_intel, copains_intel,
        goldenline_intel, nasza_klasa_intel, vk_deep_intel, odnoklassniki_intel,
        habr_intel, pikabu_intel, dtf_intel, tjournal_intel,
        kakao_intel, band_intel, cyworld_intel,
    )
    from .modules.data_science_intel import (
        kaggle_intel, huggingface_intel, paperswithcode_intel, wandb_intel,
        roboflow_intel, colab_intel, datahub_intel, data_world_intel,
        mode_analytics_intel, hex_intel, deepnote_intel, observable_intel,
        neptune_ai_intel, mlflow_intel, towards_data_science_intel,
    )
    from .modules.fashion_beauty_intel import (
        lookbook_intel, chicisimo_intel, fashionista_intel, vogue_intel,
        harpers_bazaar_intel, elle_intel, refinery29_intel, net_a_porter_intel,
        hypebeast_intel, hypebae_intel, highsnobiety_intel, complex_intel,
        depop_intel, poshmark_intel, thredup_intel,
    )
    from .modules.food_cooking_intel import (
        allrecipes_intel, food_com_intel, epicurious_intel, seriouseats_intel,
        bon_appetit_intel, food_network_intel, tasty_intel, yummly_intel,
        cookpad_intel, spoonacular_intel, yelp_deep_intel, opentable_intel,
        zomato_intel, tripadvisor_food_intel, vivino_intel,
    )
    from .modules.home_diy_intel import (
        houzz_intel, pinterest_deep_intel, apartment_therapy_intel,
        architectural_digest_intel, dwell_intel, design_milk_intel,
        dezeen_intel, archdaily_intel, freshome_intel, instructables_intel,
        hackaday_intel, adafruit_intel, thingiverse_intel, printables_intel, cults3d_intel,
    )
    from .modules.mental_health_intel import (
        betterhelp_intel, talkspace_intel, psychologytoday_intel, therapist_intel,
        goodtherapy_intel, calm_intel, headspace_intel, happify_intel,
        moodfit_intel, sanvello_intel, youper_intel, woebot_intel,
        resilience_intel, nami_intel, verywellmind_intel,
    )
    from .modules.gig_freelance_intel import (
        upwork_intel, fiverr_intel, freelancer_intel, guru_intel,
        designs99_intel, designcrowd_intel, peopleperhour_intel, envato_intel,
        creative_market_intel, redbubble_intel, society6_intel, threadless_intel,
        zazzle_intel, etsy_intel, amazon_handmade_intel,
    )
    return [
        ModuleSpec("holehe", ("email",), holehe, "account", weight=4),
        ModuleSpec("social_analyzer", ("handle",), social_analyzer_sweep, "account", weight=5),
        ModuleSpec("maigret", ("handle",), maigret_sweep, "account", weight=5),
        ModuleSpec("linkedin_deep", ("handle",), linkedin_public, "account", weight=5),
        ModuleSpec("reddit_deep", ("handle",), reddit_deep, "account", weight=5),
        ModuleSpec("spotify_deep", ("handle",), spotify_public, "account", weight=5),
        ModuleSpec("github_orgs", ("handle",), github_orgs, "signal", weight=2),
        ModuleSpec("github_repos_stats", ("handle",), github_repos_stats, "signal", weight=2),
        ModuleSpec("wayback_profile", ("handle",), wayback_profile, "exposure", weight=5),
        ModuleSpec("github_social_graph", ("handle",), github_social_graph, "signal", weight=2),
        ModuleSpec("reddit_activity", ("handle",), reddit_activity, "signal", weight=5),
        ModuleSpec("emailrep", ("email",), emailrep, "identity", weight=2),
        ModuleSpec("user_scanner", ("email",), user_scanner, "account", weight=5),
        ModuleSpec("github_commits", ("email",), github_commits, "account", weight=2),
        ModuleSpec("gravatar", ("email",), gravatar, "identity"),
        ModuleSpec("pgp", ("email",), pgp_keys, "key"),
        ModuleSpec("keyserver", ("email",), ubuntu_keyserver, "key"),
        ModuleSpec("mail_posture", ("email", "domain"), mail_posture, "signal"),
        ModuleSpec("hudsonrock", ("email",), hudson_rock, "breach"),
        ModuleSpec("xposedornot", ("email",), xposedornot, "breach"),
        ModuleSpec("xposedornot_analytics", ("email",), xposedornot_analytics, "breach"),
        ModuleSpec("leakcheck", ("email",), leakcheck, "breach"),
        ModuleSpec("pwned_password", ("password",), pwned_password, "breach"),
        ModuleSpec("github", ("handle", "email"), github_user, "account"),
        ModuleSpec("keybase", ("handle", "email"), keybase, "account"),
        ModuleSpec("bluesky", ("handle",), bluesky, "account"),
        ModuleSpec("mastodon", ("handle",), mastodon, "account"),
        ModuleSpec("mastodon_search", ("name",), mastodon_search, "account"),
        ModuleSpec("hackernews", ("handle",), hackernews, "account"),
        ModuleSpec("stackexchange", ("handle",), stackexchange, "account"),
        ModuleSpec("telegram", ("handle",), telegram, "account"),
        ModuleSpec("reddit", ("handle",), reddit_arctic, "account"),
        ModuleSpec("circadian", ("handle",), circadian, "geo"),
        ModuleSpec("npm", ("handle", "email"), npm_user, "account"),
        ModuleSpec("wmn", ("handle",), wmn_sweep, "account", weight=5),
        ModuleSpec("sherlock", ("handle",), sherlock_sweep.sweep, "account", weight=5),
        ModuleSpec("phone_meta", ("phone",), phone_meta, "identity"),
        ModuleSpec("truecaller", ("phone",), truecaller_lookup, "identity", weight=3),
        ModuleSpec("paste_search", ("email", "handle"), paste_search, "breach", weight=2),
        ModuleSpec("nexfil", ("handle",), nexfil_sweep, "account", weight=5),
        ModuleSpec("socialscan", ("email",), socialscan_email, "account", weight=5),
        ModuleSpec("osrf", ("handle",), osrf_sweep, "account", weight=5),
        ModuleSpec("deep_dorks", ("email", "handle"), deep_dorks, "exposure", weight=5),
        ModuleSpec("email_hunter", ("name",), email_hunter, "identity", weight=2),
        ModuleSpec("data_broker", ("email", "name", "handle"), data_broker_check, "exposure", weight=5),
        ModuleSpec("github_search", ("email", "handle"), github_code_search, "exposure", weight=2),
        ModuleSpec("telegram_deep", ("handle",), telegram_deep_search, "account", weight=2),
        ModuleSpec("pypi_npm", ("handle", "email"), pypi_npm_search, "account", weight=2),
        ModuleSpec("specialist", ("handle",), specialist_sweep, "account", weight=5),
        ModuleSpec("dns_recon", ("domain",), dns_recon, "signal", weight=1),
        ModuleSpec("bio_fingerprint", ("handle",), bio_fingerprint, "exposure", weight=5),
        ModuleSpec("ip_intel", ("ip",), ip_intel, "signal", weight=1),
        ModuleSpec("news_dorks", ("email", "handle"), news_dorks, "exposure", weight=5),
        ModuleSpec("whois_pivot", ("email", "name"), whois_pivot, "signal", weight=5),
        ModuleSpec("gmail_osint", ("email",), gmail_osint, "account", weight=2),
        ModuleSpec("github_extended", ("handle",), github_extended, "signal", weight=2),
        ModuleSpec("avatar_search", ("handle",), avatar_search, "signal", weight=5),
        ModuleSpec("stackoverflow_deep", ("handle",), stackoverflow_deep, "account", weight=2),
        ModuleSpec("medium_deep", ("handle",), medium_deep, "account", weight=2),
        ModuleSpec("fediverse_search", ("handle",), fediverse_search, "account", weight=2),
        ModuleSpec("google_maps_reviews", ("handle",), google_maps_reviews, "account", weight=5),
        ModuleSpec("phone_deep", ("phone",), phone_deep, "signal", weight=2),
        ModuleSpec("paste_intel", ("email", "handle"), paste_intel, "breach", weight=2),
        ModuleSpec("activity_clock", ("handle",), activity_clock, "signal", weight=2),
        ModuleSpec("username_permutation", ("email", "name"), username_permutation, "signal", weight=1),
        ModuleSpec("breach_timeline", ("email",), breach_timeline, "breach", weight=2),
        ModuleSpec("corporate_intel", ("domain", "name"), corporate_intel, "signal", weight=2),
        ModuleSpec("hackernews_deep", ("handle",), hackernews_deep, "account", weight=2),
        ModuleSpec("bluesky_deep", ("handle",), bluesky_deep, "account", weight=2),
        ModuleSpec("pkg_author", ("handle",), pkg_author, "identity", weight=2),
        ModuleSpec("cms_author", ("handle",), cms_author, "account", weight=2),
        ModuleSpec("leetcode_profile", ("handle",), leetcode_profile, "account", weight=2),
        ModuleSpec("gaming_deep", ("handle",), gaming_deep, "account", weight=2),
        ModuleSpec("academic_search", ("handle", "name"), academic_search, "account", weight=2),
        ModuleSpec("gravatar_osint", ("email",), gravatar_osint, "identity", weight=2),
        ModuleSpec("social_links", ("domain", "url"), social_links, "signal", weight=2),
        ModuleSpec("telegram_channel", ("handle",), telegram_channel, "account", weight=2),
        ModuleSpec("appstore_lookup", ("handle", "email", "name"), appstore_lookup, "account", weight=2),
        ModuleSpec("wayback_email", ("email", "handle"), wayback_email, "signal", weight=5),
        ModuleSpec("crt_email", ("email", "domain"), crt_email, "identity", weight=5),
        ModuleSpec("youtube_deep", ("handle",), youtube_deep, "account", weight=2),
        ModuleSpec("instagram_osint", ("handle",), instagram_osint, "account", weight=2),
        ModuleSpec("tiktok_deep", ("handle",), tiktok_deep, "account", weight=2),
        ModuleSpec("linkedin_public", ("handle",), linkedin_public, "account", weight=2),
        ModuleSpec("email_pattern_gen", ("name",), email_pattern_gen, "identity", weight=1),
        ModuleSpec("spotify_artist", ("handle",), spotify_artist, "account", weight=2),
        ModuleSpec("pinterest_deep", ("handle",), pinterest_deep, "account", weight=2),
        ModuleSpec("twitch_deep", ("handle",), twitch_deep, "account", weight=2),
        ModuleSpec("webmention_search", ("handle", "email", "name"), webmention_search, "signal", weight=5),
        ModuleSpec("github_sponsors", ("handle",), github_sponsors, "signal", weight=2),
        ModuleSpec("keybase_proofs", ("handle",), keybase_proofs, "account", weight=2),
        ModuleSpec("email_header_analysis", ("email",), email_header_analysis, "signal", weight=1),
        ModuleSpec("gitlab_extended", ("handle",), gitlab_extended, "account", weight=2),
        ModuleSpec("bitbucket_profile", ("handle",), bitbucket_profile, "account", weight=2),
        ModuleSpec("devto_profile", ("handle",), devto_profile, "account", weight=2),
        ModuleSpec("medium_profile", ("handle",), medium_profile, "account", weight=2),
        ModuleSpec("product_hunt", ("handle",), product_hunt, "account", weight=2),
        ModuleSpec("npm_extended", ("handle",), npm_extended, "signal", weight=2),
        ModuleSpec("instagram_graph", ("handle",), instagram_graph, "account", weight=2),
        ModuleSpec("tumblr_profile", ("handle",), tumblr_profile, "account", weight=2),
        ModuleSpec("quora_profile", ("handle",), quora_profile, "identity", weight=2),
        ModuleSpec("github_advanced", ("handle",), github_advanced, "signal", weight=2),
        ModuleSpec("google_scholar", ("handle", "name"), google_scholar, "identity", weight=2),
        ModuleSpec("snapchat_profile", ("handle",), snapchat_profile, "account", weight=2),
        ModuleSpec("reddit_advanced", ("handle",), reddit_advanced, "signal", weight=2),
        ModuleSpec("discord_lookup", ("handle",), discord_lookup, "account", weight=2),
        ModuleSpec("telegram_advanced", ("handle",), telegram_advanced, "signal", weight=2),
        ModuleSpec("domain_advanced", ("domain",), domain_advanced, "signal", weight=2),
        ModuleSpec("vimeo_profile", ("handle",), vimeo_profile, "account", weight=2),
        ModuleSpec("flickr_profile", ("handle",), flickr_profile, "account", weight=2),
        ModuleSpec("strava_lookup", ("handle",), strava_lookup, "identity", weight=2),
        ModuleSpec("chess_profiles", ("handle",), chess_profiles, "account", weight=2),
        ModuleSpec("glassdoor_intel", ("name",), glassdoor_intel, "signal", weight=2),
        ModuleSpec("design_platforms", ("handle",), design_platforms, "account", weight=2),
        ModuleSpec("music_platforms", ("handle",), music_platforms, "account", weight=2),
        ModuleSpec("sports_identity", ("handle",), sports_identity, "identity", weight=2),
        ModuleSpec("tryhackme_htb", ("handle",), tryhackme_htb, "account", weight=2),
        ModuleSpec("wellfound_profile", ("handle",), wellfound_profile, "account", weight=2),
        ModuleSpec("github_org_intel", ("handle",), github_org_intel, "signal", weight=2),
        ModuleSpec("mastodon_deep", ("handle",), mastodon_deep, "account", weight=2),
        ModuleSpec("huggingface_deep", ("handle",), huggingface_deep, "account", weight=2),
        ModuleSpec("github_pages_intel", ("handle",), github_pages_intel, "identity", weight=2),
        ModuleSpec("internet_archive_deep", ("handle", "name", "email"), internet_archive_deep, "signal", weight=5),
        ModuleSpec("peerlist_profile", ("handle",), peerlist_profile, "account", weight=2),
        ModuleSpec("email_intel_advanced", ("email",), email_intel_advanced, "identity", weight=1),
        ModuleSpec("roblox_gaming", ("handle",), roblox_gaming, "account", weight=2),
        ModuleSpec("telegram_username_search", ("handle",), telegram_username_search, "signal", weight=2),
        ModuleSpec("domain_emails", ("domain", "email"), domain_emails, "identity", weight=2),
        ModuleSpec("linkedin_company", ("name", "domain"), linkedin_company, "signal", weight=2),
        ModuleSpec("image_dorks", ("email", "handle", "name"), image_dorks, "signal", weight=2),
        ModuleSpec("cashapp_venmo", ("handle",), cashapp_venmo, "identity", weight=2),
        ModuleSpec("academia_platforms", ("name",), academia_platforms, "signal", weight=2),
        ModuleSpec("github_contributions", ("handle",), github_contributions, "identity", weight=2),
        ModuleSpec("dns_history", ("domain",), dns_history, "signal", weight=2),
        ModuleSpec("social_follower_intel", ("handle",), social_follower_intel, "signal", weight=2),
        ModuleSpec("phone_intel", ("phone",), phone_intel, "identity", weight=1),
        ModuleSpec("substack_ghost", ("handle",), substack_ghost, "account", weight=2),
        ModuleSpec("replit_codepen", ("handle",), replit_codepen, "account", weight=2),
        ModuleSpec("artstation_deviantart", ("handle",), artstation_deviantart, "account", weight=2),
        ModuleSpec("linktree_bio", ("handle",), linktree_bio, "signal", weight=2),
        ModuleSpec("calendly_intel", ("handle",), calendly_intel, "identity", weight=2),
        ModuleSpec("kick_odysee", ("handle",), kick_odysee, "account", weight=2),
        ModuleSpec("freecodecamp_credly", ("handle",), freecodecamp_credly, "signal", weight=2),
        ModuleSpec("ens_web3", ("handle",), ens_web3, "signal", weight=2),
        ModuleSpec("indiehackers_lobsters", ("handle",), indiehackers_lobsters, "account", weight=2),
        ModuleSpec("etsy_gumroad", ("handle",), etsy_gumroad, "account", weight=2),
        ModuleSpec("vk_regional", ("handle",), vk_regional, "account", weight=2),
        ModuleSpec("podcast_rss", ("name",), podcast_rss, "identity", weight=2),
        ModuleSpec("domain_threat_intel", ("domain",), domain_threat_intel, "signal", weight=2),
        ModuleSpec("opensea_nft", ("handle",), opensea_nft, "account", weight=2),
        ModuleSpec("people_search", ("name", "email"), people_search, "exposure", weight=2),
        ModuleSpec("github_gist_intel", ("handle",), github_gist_intel, "identity", weight=2),
        ModuleSpec("url_seed_handler", ("url",), url_seed_handler, "identity", weight=1),
        ModuleSpec("document_dorks", ("handle",), document_dorks, "account", weight=2),
        ModuleSpec("gaming_identity", ("handle",), gaming_identity, "account", weight=2),
        ModuleSpec("music_publishing", ("handle",), music_publishing, "account", weight=2),
        ModuleSpec("whois_deep", ("domain",), whois_deep, "identity", weight=2),
        ModuleSpec("email_header_intel", ("name",), email_header_intel, "identity", weight=2),
        ModuleSpec("dating_platforms", ("handle",), dating_platforms, "account", weight=2),
        ModuleSpec("professional_networks", ("handle",), professional_networks, "account", weight=2),
        ModuleSpec("cloud_storage_intel", ("handle",), cloud_storage_intel, "account", weight=2),
        ModuleSpec("cv_resume_intel", ("handle",), cv_resume_intel, "identity", weight=2),
        ModuleSpec("ip_geolocation", ("ip",), ip_geolocation, "identity", weight=2),
        ModuleSpec("handle_cross_check", ("handle",), handle_cross_check, "account", weight=2),
        ModuleSpec("instagram_deep", ("handle",), instagram_deep, "identity", weight=2),
        ModuleSpec("twitter_deep", ("handle",), twitter_deep, "identity", weight=2),
        ModuleSpec("github_advanced2", ("handle",), github_advanced2, "identity", weight=2),
        ModuleSpec("ssl_certificate", ("domain",), ssl_certificate, "identity", weight=2),
        ModuleSpec("github_deep_search", ("email", "name"), github_deep_search, "exposure", weight=2),
        ModuleSpec("telegram_advanced2", ("handle",), telegram_advanced2, "account", weight=2),
        ModuleSpec("linkedin_intel", ("handle",), linkedin_intel, "identity", weight=2),
        ModuleSpec("tiktok_intel", ("handle",), tiktok_intel, "identity", weight=2),
        ModuleSpec("email_provider_intel", ("email",), email_provider_intel, "identity", weight=2),
        ModuleSpec("strava_fitness", ("handle",), strava_fitness, "identity", weight=2),
        ModuleSpec("devto_hashnode", ("handle",), devto_hashnode, "identity", weight=2),
        ModuleSpec("image_search", ("handle", "email"), image_search, "signal", weight=2),
        ModuleSpec("npm_pypi_intel", ("handle",), npm_pypi_intel, "signal", weight=2),
        ModuleSpec("pinterest_intel", ("handle", "url"), pinterest_intel, "identity", weight=2),
        ModuleSpec("discord_intel", ("handle",), discord_intel, "account", weight=2),
        ModuleSpec("corporate_registry", ("name", "domain"), corporate_registry, "identity", weight=2),
        ModuleSpec("geo_intel", ("name",), geo_intel, "signal", weight=2),
        ModuleSpec("email_deep", ("email",), email_deep, "identity", weight=2),
        ModuleSpec("payment_intel", ("handle",), payment_intel, "identity", weight=2),
        ModuleSpec("osint_frameworks", ("handle",), osint_frameworks, "account", weight=2),
        ModuleSpec("mastodon_handle_deep", ("handle",), mastodon_handle_deep, "account", weight=2),
        ModuleSpec("telegram_groups_intel", ("handle",), telegram_groups_intel, "account", weight=2),
        ModuleSpec("github_actions_intel", ("handle",), github_actions_intel, "signal", weight=2),
        ModuleSpec("domain_footprint", ("domain",), domain_footprint, "signal", weight=2),
        ModuleSpec("email_validation_deep", ("email",), email_validation_deep, "identity", weight=2),
        ModuleSpec("leetcode_codeforces", ("handle",), leetcode_codeforces, "identity", weight=2),
        ModuleSpec("github_commits_deep", ("handle",), github_commits_deep, "identity", weight=2),
        ModuleSpec("rss_feed_intel", ("handle",), rss_feed_intel, "identity", weight=2),
        ModuleSpec("instagram_threads", ("handle",), instagram_threads, "account", weight=2),
        ModuleSpec("email_breach_intel", ("email",), email_breach_intel, "breach", weight=2),
        ModuleSpec("handle_history", ("handle",), handle_history, "signal", weight=2),
        ModuleSpec("cv_intel", ("handle",), cv_intel, "identity", weight=2),
        ModuleSpec("domain_registration", ("domain",), domain_registration, "identity", weight=2),
        ModuleSpec("telegram_bot_intel", ("handle",), telegram_bot_intel, "account", weight=2),
        ModuleSpec("email_account_intel", ("email",), email_account_intel, "identity", weight=2),
        ModuleSpec("github_org_deep", ("handle",), github_org_deep, "signal", weight=2),
        ModuleSpec("phone_carrier_intel", ("phone",), phone_carrier_intel, "signal", weight=2),
        ModuleSpec("workplace_intel", ("domain", "name"), workplace_intel, "signal", weight=2),
        ModuleSpec("apple_developer_intel", ("handle",), apple_developer_intel, "identity", weight=2),
        ModuleSpec("internet_identity", ("ip",), internet_identity, "signal", weight=2),
        ModuleSpec("github_stars_intel", ("handle",), github_stars_intel, "signal", weight=2),
        ModuleSpec("newsletter_intel", ("handle",), newsletter_intel, "account", weight=2),
        ModuleSpec("academic_deep", ("handle", "name"), academic_deep, "identity", weight=2),
        ModuleSpec("image_intel", ("image", "email"), image_intel, "identity", weight=2),
        ModuleSpec("domain_subdomain", ("domain",), domain_subdomain, "signal", weight=2),
        ModuleSpec("email_header_deep", ("email",), email_header_deep, "signal", weight=1),
        ModuleSpec("social_media_archive", ("handle",), social_media_archive, "signal", weight=2),
        ModuleSpec("product_intel", ("handle",), product_intel, "account", weight=2),
        ModuleSpec("forum_intel", ("handle",), forum_intel, "account", weight=2),
        ModuleSpec("dns_pivot", ("domain",), dns_pivot, "signal", weight=2),
        ModuleSpec("github_ecosystem", ("handle",), github_ecosystem, "identity", weight=2),
        ModuleSpec("breach_intel_deep", ("email",), breach_intel_deep, "signal", weight=2),
        ModuleSpec("url_seed_deep", ("url",), url_seed_deep, "identity", weight=2),
        ModuleSpec("gaming_deep2", ("handle",), gaming_deep2, "account", weight=2),
        ModuleSpec("music_deep", ("handle",), music_deep, "account", weight=2),
        ModuleSpec("domain_cert", ("domain",), domain_cert, "signal", weight=2),
        ModuleSpec("handle_permute", ("handle",), handle_permute, "signal", weight=2),
        ModuleSpec("financial_intel", ("handle",), financial_intel, "account", weight=2),
        ModuleSpec("journalist_intel", ("handle", "name"), journalist_intel, "account", weight=2),
        ModuleSpec("osint_aggregator", ("handle",), osint_aggregator, "identity", weight=2),
        ModuleSpec("dossier_builder", ("handle", "email"), dossier_builder, "identity", weight=1),
        ModuleSpec("dating_deep", ("handle",), dating_deep, "account", weight=2),
        ModuleSpec("telegram_deep2", ("handle",), telegram_deep2, "account", weight=2),
        ModuleSpec("domain_history", ("domain",), domain_history, "signal", weight=2),
        ModuleSpec("llm_enrichment", ("handle", "email", "name"), llm_enrichment, "signal", weight=1),
        ModuleSpec("llm_profile_scraper", ("handle",), llm_profile_scraper, "profile", weight=3),
        ModuleSpec("llm_profile_extractor", ("handle", "email"), llm_profile_extractor, "profile", weight=2),
        ModuleSpec("llm_bio_extractor", ("handle",), llm_bio_extractor, "signal", weight=2),
        ModuleSpec("llm_breach_extractor", ("email",), llm_breach_extractor, "breach", weight=2),
        ModuleSpec("people_intel", ("name",), people_intel, "identity", weight=2),
        ModuleSpec("instagram_deep2", ("handle",), instagram_deep2, "account", weight=2),
        ModuleSpec("tiktok_deep2", ("handle",), tiktok_deep2, "account", weight=2),
        ModuleSpec("email_domain_intel", ("email", "domain"), email_domain_intel, "signal", weight=2),
        ModuleSpec("osint_dorker", ("handle", "email", "name", "domain"), osint_dorker, "signal", weight=2),
        ModuleSpec("github_social_intel", ("handle",), github_social_intel, "identity", weight=2),
        ModuleSpec("twitter_social_intel", ("handle",), twitter_social_intel, "account", weight=2),
        ModuleSpec("reddit_social_intel", ("handle",), reddit_social_intel, "account", weight=2),
        ModuleSpec("github_email_extractor", ("handle",), github_email_extractor, "identity", weight=2),
        ModuleSpec("domain_pivot", ("domain",), domain_pivot, "signal", weight=2),
        ModuleSpec("email_permutation_intel", ("email", "name"), email_permutation_intel, "identity", weight=2),
        ModuleSpec("paste_deep", ("handle", "email"), paste_deep, "breach", weight=2),
        ModuleSpec("wayback_intel", ("handle", "domain"), wayback_intel, "signal", weight=2),
        ModuleSpec("github_advanced3", ("handle",), github_advanced3, "identity", weight=2),
        ModuleSpec("fediverse_deep", ("handle",), fediverse_deep, "account", weight=2),
        ModuleSpec("namecheck_deep", ("handle",), namecheck_deep, "account", weight=2),
        ModuleSpec("email_intel_deep", ("email",), email_intel_deep, "identity", weight=2),
        ModuleSpec("people_search_deep", ("name",), people_search_deep, "signal", weight=2),
        ModuleSpec("ip_intel_deep", ("ip",), ip_intel_deep, "signal", weight=2),
        ModuleSpec("blog_intel", ("handle",), blog_intel, "account", weight=2),
        ModuleSpec("tech_stack_intel", ("domain",), tech_stack_intel, "signal", weight=2),
        ModuleSpec("npm_deep", ("handle",), npm_deep, "identity", weight=2),
        ModuleSpec("academic_intel", ("name",), academic_intel, "identity", weight=2),
        ModuleSpec("social_graph_intel", ("handle",), social_graph_intel, "account", weight=2),
        ModuleSpec("osint_frameworks_deep", ("handle",), osint_frameworks_deep, "account", weight=2),
        ModuleSpec("dossier_deep", ("handle",), dossier_deep, "identity", weight=2),
        ModuleSpec("image_reverse_intel", ("handle",), image_reverse_intel, "signal", weight=2),
        ModuleSpec("handle_cross_intel", ("handle",), handle_cross_intel, "account", weight=2),
        ModuleSpec("telegram_intel_deep", ("handle",), telegram_intel_deep, "account", weight=2),
        ModuleSpec("crunchbase_intel", ("handle",), crunchbase_intel, "account", weight=2),
        ModuleSpec("github_contributions_intel", ("handle",), github_contributions_intel, "signal", weight=2),
        ModuleSpec("domain_deep", ("domain",), domain_deep, "signal", weight=2),
        ModuleSpec("music_intel", ("handle",), music_intel, "account", weight=2),
        ModuleSpec("gaming_intel", ("handle",), gaming_intel, "account", weight=2),
        ModuleSpec("portfolio_intel", ("handle",), portfolio_intel, "account", weight=2),
        ModuleSpec("location_intel", ("handle",), location_intel, "identity", weight=2),
        ModuleSpec("advertising_intel", ("handle",), advertising_intel, "signal", weight=2),
        ModuleSpec("groq_deep_enrichment", ("handle",), groq_deep_enrichment, "identity", weight=5),
        ModuleSpec("certificate_intel", ("domain",), certificate_intel, "signal", weight=2),
        ModuleSpec("threat_intel", ("domain",), threat_intel, "exposure", weight=2),
        ModuleSpec("github_deep2", ("handle",), github_deep2, "signal", weight=2),
        ModuleSpec("instagram_deep3", ("handle",), instagram_deep3, "account", weight=2),
        ModuleSpec("twitter_deep2", ("handle",), twitter_deep2, "account", weight=2),
        ModuleSpec("name_intel", ("name",), name_intel, "identity", weight=3),
        ModuleSpec("deepweb_intel", ("email",), deepweb_intel, "exposure", weight=2),
        ModuleSpec("photo_intel", ("handle",), photo_intel, "identity", weight=2),
        ModuleSpec("corporate_intel2", ("email",), corporate_intel2, "identity", weight=2),
        ModuleSpec("wayback_deep", ("handle",), wayback_deep, "account", weight=2),
        ModuleSpec("github_code_search", ("email",), github_code_search, "exposure", weight=2),
        ModuleSpec("email_dns_intel", ("email",), email_dns_intel, "identity", weight=2),
        ModuleSpec("tiktok_deep3", ("handle",), tiktok_deep3, "account", weight=2),
        ModuleSpec("reddit_deep2", ("handle",), reddit_deep2, "account", weight=2),
        ModuleSpec("linkedin_deep2", ("handle",), linkedin_deep2, "identity", weight=2),
        ModuleSpec("phone_deep2", ("phone",), phone_deep2, "identity", weight=2),
        ModuleSpec("faceit_intel", ("handle",), faceit_intel, "account", weight=2),
        ModuleSpec("link_aggregator_intel", ("handle",), link_aggregator_intel, "account", weight=2),
        ModuleSpec("jobboard_intel", ("handle",), jobboard_intel, "identity", weight=2),
        ModuleSpec("ip_intel_deep2", ("ip",), ip_intel_deep2, "identity", weight=2),
        ModuleSpec("rss_intel", ("handle",), rss_intel, "identity", weight=2),
        ModuleSpec("domain_pivot2", ("domain",), domain_pivot2, "identity", weight=2),
        ModuleSpec("volunteer_intel", ("handle",), volunteer_intel, "identity", weight=2),
        ModuleSpec("crypto_intel", ("handle",), crypto_intel, "identity", weight=2),
        ModuleSpec("public_records_intel", ("name",), public_records_intel, "identity", weight=3),
        ModuleSpec("academic_network_intel", ("handle",), academic_network_intel, "identity", weight=2),
        ModuleSpec("data_broker_deep", ("handle",), data_broker_deep, "identity", weight=2),
        ModuleSpec("art_platform_intel", ("handle",), art_platform_intel, "identity", weight=2),
        ModuleSpec("travel_intel", ("handle",), travel_intel, "identity", weight=2),
        ModuleSpec("music_platform_intel", ("handle",), music_platform_intel, "identity", weight=2),
        ModuleSpec("devops_intel", ("handle",), devops_intel, "identity", weight=2),
        ModuleSpec("influencer_intel", ("handle",), influencer_intel, "account", weight=2),
        ModuleSpec("fediverse_intel", ("handle",), fediverse_intel, "identity", weight=2),
        ModuleSpec("handle_variation_intel", ("handle",), handle_variation_intel, "account", weight=2),
        ModuleSpec("domain_deep_intel", ("domain",), domain_deep_intel, "signal", weight=2),
        ModuleSpec("social_sharing_intel", ("handle",), social_sharing_intel, "identity", weight=2),
        ModuleSpec("dating_app_intel", ("handle",), dating_app_intel, "account", weight=2),
        ModuleSpec("professional_intel", ("handle",), professional_intel, "identity", weight=2),
        ModuleSpec("namecheck_intel", ("handle",), namecheck_intel, "identity", weight=2),
        ModuleSpec("newsletter_deep_intel", ("handle",), newsletter_deep_intel, "identity", weight=2),
        ModuleSpec("opensource_intel", ("handle",), opensource_intel, "identity", weight=2),
        ModuleSpec("social_graph_deep", ("handle",), social_graph_deep, "signal", weight=2),
        ModuleSpec("iot_intel", ("ip", "domain"), iot_intel, "signal", weight=2),
        ModuleSpec("alt_social_intel", ("handle",), alt_social_intel, "identity", weight=2),
        ModuleSpec("regional_social_intel", ("handle",), regional_social_intel, "identity", weight=2),
        ModuleSpec("hobby_intel", ("handle",), hobby_intel, "identity", weight=2),
        ModuleSpec("public_record_deep", ("name",), public_record_deep, "identity", weight=2),
        ModuleSpec("email_forensics", ("email",), email_forensics, "identity", weight=2),
        ModuleSpec("telegram_deep_intel", ("handle",), telegram_deep_intel, "identity", weight=2),
        ModuleSpec("instagram_deep4", ("handle",), instagram_deep4, "identity", weight=2),
        ModuleSpec("geospatial_intel", ("handle", "ip"), geospatial_intel, "signal", weight=2),
        ModuleSpec("crypto_deep_intel", ("handle",), crypto_deep_intel, "identity", weight=2),
        ModuleSpec("snapchat_deep_intel", ("handle",), snapchat_deep_intel, "identity", weight=2),
        ModuleSpec("medium_deep_intel", ("handle",), medium_deep_intel, "identity", weight=2),
        ModuleSpec("youtube_deep_intel", ("handle",), youtube_deep_intel, "signal", weight=2),
        ModuleSpec("tiktok_deep4", ("handle",), tiktok_deep4, "identity", weight=2),
        ModuleSpec("pinterest_deep_intel", ("handle", "url"), pinterest_deep_intel, "identity", weight=2),
        ModuleSpec("quora_intel", ("handle",), quora_intel, "identity", weight=2),
        ModuleSpec("url_intel", ("url",), url_intel, "signal", weight=1),
        ModuleSpec("photo_sharing_intel", ("handle",), photo_sharing_intel, "identity", weight=2),
        ModuleSpec("video_platform_intel", ("handle",), video_platform_intel, "identity", weight=2),
        ModuleSpec("music_streaming_intel", ("handle",), music_streaming_intel, "identity", weight=2),
        ModuleSpec("sports_intel", ("handle",), sports_intel, "identity", weight=2),
        ModuleSpec("podcast_intel", ("handle",), podcast_intel, "identity", weight=2),
        ModuleSpec("developer_identity_intel", ("handle",), developer_identity_intel, "identity", weight=2),
        ModuleSpec("food_intel", ("handle",), food_intel, "identity", weight=2),
        ModuleSpec("ecommerce_intel", ("handle",), ecommerce_intel, "identity", weight=2),
        ModuleSpec("education_intel", ("handle",), education_intel, "identity", weight=2),
        ModuleSpec("gov_records_intel", ("name", "handle"), gov_records_intel, "identity", weight=3),
        ModuleSpec("domain_history_intel", ("domain",), domain_history_intel, "signal", weight=2),
        ModuleSpec("financial_intel", ("handle",), financial_intel, "identity", weight=2),
        ModuleSpec("healthcare_intel", ("name", "handle"), healthcare_intel, "identity", weight=3),
        ModuleSpec("career_intel", ("handle",), career_intel, "identity", weight=2),
        ModuleSpec("newsletter_creator_intel", ("handle",), newsletter_creator_intel, "identity", weight=2),
        ModuleSpec("review_intel", ("handle",), review_intel, "identity", weight=2),
        ModuleSpec("web3_intel", ("handle",), web3_intel, "identity", weight=2),
        ModuleSpec("ai_platform_intel", ("handle",), ai_platform_intel, "identity", weight=2),
        ModuleSpec("gaming_deep_intel", ("handle",), gaming_deep_intel, "identity", weight=2),
        ModuleSpec("community_intel", ("handle",), community_intel, "identity", weight=2),
        ModuleSpec("regional_social_intel", ("handle",), regional_social_intel, "identity", weight=2),
        ModuleSpec("dating_intel", ("handle",), dating_intel, "identity", weight=2),
        ModuleSpec("volunteer_nonprofit_intel", ("handle",), volunteer_nonprofit_intel, "identity", weight=2),
        ModuleSpec("portfolio_intel", ("handle",), portfolio_intel, "identity", weight=2),
        ModuleSpec("email_infra_intel", ("domain",), email_infra_intel, "signal", weight=2),
        ModuleSpec("linktree_intel", ("handle",), linktree_intel, "identity", weight=2),
        ModuleSpec("username_search_intel", ("handle",), username_search_intel, "signal", weight=2),
        ModuleSpec("startup_intel", ("handle",), startup_intel, "identity", weight=2),
        ModuleSpec("public_exposure_intel", ("handle",), public_exposure_intel, "exposure", weight=2),
        ModuleSpec("ip_deep_intel", ("ip",), ip_deep_intel, "signal", weight=2),
        ModuleSpec("paste_intel", ("handle",), paste_intel, "identity", weight=2),
        ModuleSpec("art_design_intel", ("handle",), art_design_intel, "identity", weight=2),
        ModuleSpec("journalism_media_intel", ("handle",), journalism_media_intel, "identity", weight=2),
        ModuleSpec("fitness_intel", ("handle",), fitness_intel, "identity", weight=2),
        ModuleSpec("travel_intel", ("handle",), travel_intel, "identity", weight=2),
        ModuleSpec("qa_forum_intel", ("handle",), qa_forum_intel, "identity", weight=2),
        ModuleSpec("livestream_intel", ("handle",), livestream_intel, "identity", weight=2),
        ModuleSpec("legal_intel", ("handle",), legal_intel, "signal", weight=3),
        ModuleSpec("music_artist_intel", ("handle",), music_artist_intel, "identity", weight=2),
        ModuleSpec("photo_meta_intel", ("handle",), photo_meta_intel, "identity", weight=2),
        ModuleSpec("political_intel", ("handle",), political_intel, "identity", weight=2),
        ModuleSpec("software_registry_intel", ("handle",), software_registry_intel, "identity", weight=2),
        ModuleSpec("certification_intel", ("handle",), certification_intel, "identity", weight=2),
        ModuleSpec("finance_trading_intel", ("handle",), finance_trading_intel, "identity", weight=2),
        ModuleSpec("federated_intel", ("handle",), federated_intel, "identity", weight=2),
        ModuleSpec("micro_blogging_intel", ("handle",), micro_blogging_intel, "identity", weight=2),
        ModuleSpec("devops_intel", ("handle",), devops_intel, "identity", weight=2),
        ModuleSpec("encyclopedia_intel", ("handle",), encyclopedia_intel, "identity", weight=2),
        ModuleSpec("media_aggregation_intel", ("handle",), media_aggregation_intel, "identity", weight=2),
        ModuleSpec("podcast_intel", ("handle",), podcast_intel, "identity", weight=2),
        ModuleSpec("marketplace_intel", ("handle",), marketplace_intel, "identity", weight=2),
        ModuleSpec("academic_intel", ("handle",), academic_intel, "identity", weight=2),
        ModuleSpec("sports_intel", ("handle",), sports_intel, "identity", weight=2),
        ModuleSpec("food_recipe_intel", ("handle",), food_recipe_intel, "identity", weight=2),
        ModuleSpec("gov_records_intel", ("handle",), gov_records_intel, "identity", weight=3),
        ModuleSpec("people_search_intel", ("handle",), people_search_intel, "identity", weight=3),
        ModuleSpec("phone_deep_intel", ("phone",), phone_deep_intel, "identity", weight=2),
        ModuleSpec("people_search_intel", ("handle",), people_search_intel, "identity", weight=3),
        ModuleSpec("link_aggregator_deep_intel", ("handle",), link_aggregator_deep_intel, "identity", weight=2),
        ModuleSpec("exposure_aggregator_intel", ("email",), exposure_aggregator_intel, "exposure", weight=2),
        ModuleSpec("photo_platform_intel", ("handle",), photo_platform_intel, "identity", weight=2),
        ModuleSpec("writing_blogging_intel", ("handle",), writing_blogging_intel, "identity", weight=2),
        ModuleSpec("gaming_platform_intel", ("handle",), gaming_platform_intel, "identity", weight=2),
        ModuleSpec("professional_network_intel", ("handle",), professional_network_intel, "identity", weight=2),
        ModuleSpec("domain_deep_intel", ("domain",), domain_deep_intel, "identity", weight=2),
        ModuleSpec("email_deep_pivot_intel", ("email",), email_deep_pivot_intel, "identity", weight=1),
        ModuleSpec("handle_cross_platform_intel", ("handle",), handle_cross_platform_intel, "identity", weight=2),
        ModuleSpec("app_developer_intel", ("handle",), app_developer_intel, "identity", weight=2),
        ModuleSpec("social_activism_intel", ("handle",), social_activism_intel, "identity", weight=2),
        ModuleSpec("startup_ecosystem_intel", ("handle",), startup_ecosystem_intel, "identity", weight=2),
        ModuleSpec("health_wellness_intel", ("handle",), health_wellness_intel, "identity", weight=2),
        ModuleSpec("document_intel", ("handle",), document_intel, "identity", weight=2),
        ModuleSpec("regional_platform_intel", ("handle",), regional_platform_intel, "identity", weight=2),
        ModuleSpec("creator_economy_intel", ("handle",), creator_economy_intel, "identity", weight=2),
        ModuleSpec("newsletter_platform_intel", ("handle",), newsletter_platform_intel, "identity", weight=2),
        ModuleSpec("dating_social_intel", ("handle",), dating_social_intel, "identity", weight=2),
        ModuleSpec("ecommerce_seller_intel", ("handle",), ecommerce_seller_intel, "identity", weight=2),
        ModuleSpec("finance_intel", ("handle",), finance_intel, "identity", weight=2),
        ModuleSpec("art_creative_intel", ("handle",), art_creative_intel, "identity", weight=2),
        ModuleSpec("real_estate_intel", ("handle",), real_estate_intel, "identity", weight=2),
        ModuleSpec("legal_public_intel", ("email",), legal_public_intel, "identity", weight=3),
        ModuleSpec("travel_location_intel", ("handle",), travel_location_intel, "identity", weight=2),
        ModuleSpec("finance_crypto_intel", ("handle",), finance_crypto_intel, "identity", weight=2),
        ModuleSpec("volunteer_nonprofit_intel", ("handle",), volunteer_nonprofit_intel, "identity", weight=2),
        ModuleSpec("music_artist_intel", ("handle",), music_artist_intel, "identity", weight=2),
        ModuleSpec("fitness_sports_intel", ("handle",), fitness_sports_intel, "identity", weight=2),
        ModuleSpec("diy_maker_intel", ("handle",), diy_maker_intel, "identity", weight=2),
        ModuleSpec("language_learning_intel", ("handle",), language_learning_intel, "identity", weight=2),
        ModuleSpec("architecture_design_intel", ("handle",), architecture_design_intel, "identity", weight=2),
        ModuleSpec("parenting_family_intel", ("handle",), parenting_family_intel, "identity", weight=2),
        ModuleSpec("activist_legal_intel", ("handle",), activist_legal_intel, "identity", weight=2),
        ModuleSpec("gaming_esports_intel", ("handle",), gaming_esports_intel, "identity", weight=2),
        ModuleSpec("journalism_media_intel", ("handle",), journalism_media_intel, "identity", weight=2),
        ModuleSpec("photography_visual_intel", ("handle",), photography_visual_intel, "identity", weight=2),
        ModuleSpec("tech_forum_intel", ("handle",), tech_forum_intel, "identity", weight=2),
        ModuleSpec("crowdfunding_intel", ("handle",), crowdfunding_intel, "identity", weight=2),
        ModuleSpec("realworld_identity_intel", ("handle",), realworld_identity_intel, "identity", weight=2),
        ModuleSpec("video_streaming_intel", ("handle",), video_streaming_intel, "identity", weight=2),
        ModuleSpec("dating_app_intel", ("handle",), dating_app_intel, "identity", weight=2),
        ModuleSpec("science_research_intel", ("handle",), science_research_intel, "identity", weight=2),
        ModuleSpec("political_civic_intel", ("handle",), political_civic_intel, "identity", weight=2),
        ModuleSpec("coding_challenge_intel", ("handle",), coding_challenge_intel, "identity", weight=2),
        ModuleSpec("homeservices_intel", ("handle",), homeservices_intel, "identity", weight=2),
        ModuleSpec("anime_manga_intel", ("handle",), anime_manga_intel, "identity", weight=2),
        ModuleSpec("book_reading_intel", ("handle",), book_reading_intel, "identity", weight=2),
        ModuleSpec("sports_athlete_intel", ("handle",), sports_athlete_intel, "identity", weight=2),
        ModuleSpec("photography_stock_intel", ("handle",), photography_stock_intel, "identity", weight=2),
        ModuleSpec("food_culinary_intel", ("handle",), food_culinary_intel, "identity", weight=2),
        ModuleSpec("mental_health_intel", ("handle",), mental_health_intel, "identity", weight=2),
        ModuleSpec("startup_funding_intel", ("handle",), startup_funding_intel, "identity", weight=2),
        ModuleSpec("legal_court_intel", ("handle",), legal_court_intel, "identity", weight=2),
        ModuleSpec("gaming_achievement_intel", ("handle",), gaming_achievement_intel, "identity", weight=2),
        ModuleSpec("academia_scholar_intel", ("handle",), academia_scholar_intel, "identity", weight=2),
        ModuleSpec("podcast_audio_intel", ("handle",), podcast_audio_intel, "identity", weight=2),
        ModuleSpec("elearning_course_intel", ("handle",), elearning_course_intel, "identity", weight=2),
        ModuleSpec("community_forum_intel", ("handle",), community_forum_intel, "identity", weight=2),
        ModuleSpec("domain_blogger_intel", ("handle",), domain_blogger_intel, "identity", weight=2),
        ModuleSpec("art_design_intel", ("handle",), art_design_intel, "identity", weight=2),
        ModuleSpec("finance_investing_intel", ("handle",), finance_investing_intel, "identity", weight=2),
        ModuleSpec("tech_news_intel", ("handle",), tech_news_intel, "identity", weight=2),
        ModuleSpec("open_data_intel", ("handle",), open_data_intel, "identity", weight=2),
        ModuleSpec("wellness_fitness_intel", ("handle",), wellness_fitness_intel, "identity", weight=2),
        ModuleSpec("music_production_intel", ("handle",), music_production_intel, "identity", weight=2),
        ModuleSpec("localized_social_intel", ("handle",), localized_social_intel, "identity", weight=2),
        ModuleSpec("professional_cert_intel", ("handle",), professional_cert_intel, "identity", weight=2),
        ModuleSpec("gaming_tabletop_intel", ("handle",), gaming_tabletop_intel, "identity", weight=2),
        ModuleSpec("genealogy_heritage_intel", ("handle",), genealogy_heritage_intel, "identity", weight=2),
        ModuleSpec("maker_tools_intel", ("handle",), maker_tools_intel, "identity", weight=2),
        ModuleSpec("collab_project_intel", ("handle",), collab_project_intel, "identity", weight=2),
        ModuleSpec("final_sweep_intel", ("handle",), final_sweep_intel, "identity", weight=2),
        ModuleSpec("maker_tools_link", ("email",), maker_tools_intel, "identity", weight=2),
        ModuleSpec("open_data_email", ("email",), open_data_intel, "identity", weight=2),
        ModuleSpec("phone_discovery_intel", ("email",), phone_discovery_intel, "phone", weight=2),
        ModuleSpec("phone_lookup_intel", ("phone",), phone_lookup_intel, "phone", weight=2),
        ModuleSpec("people_search_intel", ("email",), people_search_intel, "phone", weight=2),
        ModuleSpec("phone_social_intel", ("phone",), phone_social_intel, "phone", weight=2),
        ModuleSpec("email_phone_pivot", ("email",), email_phone_pivot, "phone", weight=2),
        ModuleSpec("india_social_intel", ("handle",), india_social_intel, "identity", weight=2),
        ModuleSpec("entertainment_tracking_intel", ("handle",), entertainment_tracking_intel, "identity", weight=2),
        ModuleSpec("freelance_marketplace_intel", ("handle",), freelance_marketplace_intel, "identity", weight=2),
        ModuleSpec("competitive_coding_intel", ("handle",), competitive_coding_intel, "identity", weight=2),
        ModuleSpec("speaker_conference_intel", ("handle",), speaker_conference_intel, "identity", weight=2),
        ModuleSpec("video_alt_intel", ("handle",), video_alt_intel, "identity", weight=2),
        ModuleSpec("japanese_platform_intel", ("handle",), japanese_platform_intel, "identity", weight=2),
        ModuleSpec("open_corporate_intel", ("handle",), open_corporate_intel, "identity", weight=2),
        ModuleSpec("instagram_deep_intel", ("handle",), instagram_deep_intel, "identity", weight=3),
        ModuleSpec("job_history_intel", ("handle",), job_history_intel, "identity", weight=2),
        ModuleSpec("instagram_advanced_intel", ("handle",), instagram_advanced_intel, "identity", weight=2),
        ModuleSpec("tiktok_advanced_intel", ("handle",), tiktok_advanced_intel, "identity", weight=2),
        ModuleSpec("linkedin_name_intel", ("handle",), linkedin_name_intel, "identity", weight=2),
        ModuleSpec("huggingface_intel", ("handle",), huggingface_intel, "identity", weight=2),
        ModuleSpec("replit_intel", ("handle",), replit_intel, "identity", weight=2),
        ModuleSpec("peerlist_intel", ("handle",), peerlist_intel, "identity", weight=2),
        ModuleSpec("opensea_web3_intel", ("handle",), opensea_web3_intel, "identity", weight=2),
        ModuleSpec("wattpad_bookshelf_intel", ("handle",), wattpad_bookshelf_intel, "identity", weight=2),
        ModuleSpec("matrix_fediverse_intel", ("handle",), matrix_fediverse_intel, "identity", weight=2),
        ModuleSpec("india_identity_intel", ("email",), india_identity_intel, "identity", weight=2),
        ModuleSpec("google_account_intel", ("email",), google_account_intel, "identity", weight=2),
        ModuleSpec("data_broker_intel", ("email",), data_broker_intel, "identity", weight=2),
        ModuleSpec("real_phone_finder", ("email",), real_phone_finder, "phone", weight=2),
        ModuleSpec("phone_carrier_lookup", ("phone",), phone_carrier_lookup, "phone", weight=2),
        ModuleSpec("whatsapp_intel", ("phone",), whatsapp_intel, "identity", weight=2),
        ModuleSpec("phone_number_intel", ("phone",), phone_number_intel, "phone", weight=2),
        ModuleSpec("breach_exposure_intel", ("email",), breach_exposure_intel, "exposure", weight=2),
        ModuleSpec("paste_leak_intel", ("email",), paste_leak_intel, "exposure", weight=2),
        ModuleSpec("dark_patterns_intel", ("email",), dark_patterns_intel, "exposure", weight=2),
        ModuleSpec("social_media_account_check", ("email",), social_media_account_check, "account", weight=2),
        ModuleSpec("real_identity_pivot", ("email",), real_identity_pivot, "identity", weight=2),
        ModuleSpec("google_dork_intel", ("email",), google_dork_intel, "exposure", weight=2),
        ModuleSpec("darkweb_surface_intel", ("email",), darkweb_surface_intel, "exposure", weight=2),
        ModuleSpec("mass_account_checker", ("email",), mass_account_checker, "account", weight=2),
        ModuleSpec("phone_from_email_intel", ("email",), phone_from_email_intel, "phone", weight=2),
        ModuleSpec("social_graph_account_intel", ("handle",), social_graph_account_intel, "account", weight=2),
        ModuleSpec("chess_deep_intel", ("handle",), chess_deep_intel, "identity", weight=2),
        ModuleSpec("letterboxd_intel", ("handle",), letterboxd_intel, "identity", weight=2),
        ModuleSpec("gig_economy_intel", ("handle",), gig_economy_intel, "identity", weight=2),
        ModuleSpec("coding_platform_intel", ("handle",), coding_platform_intel, "identity", weight=2),
        ModuleSpec("gravatar_full_intel", ("email",), gravatar_full_intel, "identity", weight=1),
        ModuleSpec("email_account_discovery", ("email",), email_account_discovery, "account", weight=2),
        ModuleSpec("hibp_breach_intel", ("email",), hibp_breach_intel, "exposure", weight=2),
        ModuleSpec("xon_breach_detail", ("email",), xon_breach_detail, "exposure", weight=1),
        ModuleSpec("goodreads_intel", ("handle",), goodreads_intel, "identity", weight=2),
        ModuleSpec("travel_nomad_intel", ("handle",), travel_nomad_intel, "identity", weight=2),
        ModuleSpec("music_deep_intel", ("handle",), music_deep_intel, "identity", weight=2),
        ModuleSpec("knowledge_sharing_intel", ("handle",), knowledge_sharing_intel, "identity", weight=2),
        ModuleSpec("niche_social_intel", ("handle",), niche_social_intel, "identity", weight=2),
        ModuleSpec("ecommerce_seller_deep_intel", ("handle",), ecommerce_seller_deep_intel, "identity", weight=2),
        ModuleSpec("portfolio_site_intel", ("handle",), portfolio_site_intel, "identity", weight=2),
        ModuleSpec("review_intel_deep", ("handle",), review_intel_deep, "identity", weight=2),
        ModuleSpec("speedrun_gaming_intel", ("handle",), speedrun_gaming_intel, "identity", weight=2),
        ModuleSpec("crypto_web3_intel", ("handle",), crypto_web3_intel, "identity", weight=2),
        ModuleSpec("podcast_host_intel", ("handle",), podcast_host_intel, "identity", weight=2),
        ModuleSpec("open_source_intel", ("handle",), open_source_intel, "identity", weight=2),
        ModuleSpec("volunteer_nonprofit_intel", ("handle",), volunteer_nonprofit_intel, "identity", weight=2),
        ModuleSpec("location_checkin_intel", ("handle",), location_checkin_intel, "identity", weight=2),
        ModuleSpec("gaming_esports_deep_intel", ("handle",), gaming_esports_deep_intel, "identity", weight=2),
        ModuleSpec("professional_learning_intel", ("handle",), professional_learning_intel, "identity", weight=2),
        ModuleSpec("dev_community_intel", ("handle",), dev_community_intel, "identity", weight=2),
        ModuleSpec("art_design_intel", ("handle",), art_design_intel, "identity", weight=2),
        ModuleSpec("sports_fitness_intel", ("handle",), sports_fitness_intel, "identity", weight=2),
        ModuleSpec("language_learning_intel", ("handle",), language_learning_intel, "identity", weight=2),
        ModuleSpec("crowdfunding_intel", ("handle",), crowdfunding_intel, "identity", weight=2),
        ModuleSpec("photography_intel", ("handle",), photography_intel, "identity", weight=2),
        ModuleSpec("news_blogging_intel", ("handle",), news_blogging_intel, "identity", weight=2),
        ModuleSpec("book_reading_intel", ("handle",), book_reading_intel, "identity", weight=2),
        ModuleSpec("food_cooking_intel", ("handle",), food_cooking_intel, "identity", weight=2),
        ModuleSpec("dating_social_intel", ("handle",), dating_social_intel, "identity", weight=2),
        ModuleSpec("music_production_intel", ("handle",), music_production_intel, "identity", weight=2),
        ModuleSpec("video_streaming_intel", ("handle",), video_streaming_intel, "identity", weight=2),
        ModuleSpec("academic_research_intel", ("handle",), academic_research_intel, "identity", weight=2),
        ModuleSpec("finance_investing_intel", ("handle",), finance_investing_intel, "identity", weight=2),
        ModuleSpec("diy_maker_intel", ("handle",), diy_maker_intel, "identity", weight=2),
        ModuleSpec("gaming_platform_intel", ("handle",), gaming_platform_intel, "identity", weight=2),
        ModuleSpec("wellness_health_intel", ("handle",), wellness_health_intel, "identity", weight=2),
        ModuleSpec("elearning_cert_intel", ("handle",), elearning_cert_intel, "identity", weight=2),
        ModuleSpec("regional_social_intel", ("handle",), regional_social_intel, "identity", weight=2),
        ModuleSpec("professional_network_intel", ("handle",), professional_network_intel, "identity", weight=2),
        ModuleSpec("anime_manga_intel", ("handle",), anime_manga_intel, "identity", weight=2),
        ModuleSpec("startup_entrepreneur_intel", ("handle",), startup_entrepreneur_intel, "identity", weight=2),
        ModuleSpec("political_civic_intel", ("handle",), political_civic_intel, "identity", weight=2),
        ModuleSpec("sports_reference_intel", ("handle",), sports_reference_intel, "identity", weight=2),
        ModuleSpec("lifestyle_fashion_intel", ("handle",), lifestyle_fashion_intel, "identity", weight=2),
        ModuleSpec("github_extended_intel", ("handle",), github_extended_intel, "identity", weight=2),
        ModuleSpec("travel_booking_intel", ("handle",), travel_booking_intel, "identity", weight=2),
        ModuleSpec("volunteer_service_intel", ("handle",), volunteer_service_intel, "identity", weight=2),
        ModuleSpec("genealogy_heritage_intel", ("handle",), genealogy_heritage_intel, "identity", weight=2),
        ModuleSpec("education_email_intel", ("email",), education_email_intel, "identity", weight=2),
        ModuleSpec("volunteering_intel", ("email", "handle"), volunteering_intel, "identity", weight=2),
        ModuleSpec("local_community_intel", ("email",), local_community_intel, "identity", weight=2),
        ModuleSpec("professional_networking_intel", ("handle",), professional_networking_intel, "identity", weight=2),
        ModuleSpec("cryptocurrency_intel", ("handle",), cryptocurrency_intel, "identity", weight=2),
        ModuleSpec("podcast_platforms_intel", ("handle",), podcast_platforms_intel, "identity", weight=2),
        ModuleSpec("political_donation_intel", ("email", "name"), political_donation_intel, "identity", weight=3),
        ModuleSpec("job_posting_intel", ("email", "handle"), job_posting_intel, "identity", weight=2),
        ModuleSpec("discord_community_intel", ("handle",), discord_community_intel, "identity", weight=2),
        ModuleSpec("email_header_intel", ("email",), email_header_intel, "exposure", weight=2),
        ModuleSpec("username_variation_intel", ("handle",), username_variation_intel, "account", weight=2),
        ModuleSpec("newsletter_intel", ("handle",), newsletter_intel, "identity", weight=2),
        ModuleSpec("domain_registration_intel", ("email",), domain_registration_intel, "domain", weight=2),
        ModuleSpec("app_store_intel", ("handle",), app_store_intel, "identity", weight=2),
        ModuleSpec("github_org_intel", ("handle",), github_org_intel, "identity", weight=2),
        ModuleSpec("npm_package_intel", ("handle",), npm_package_intel, "identity", weight=2),
        ModuleSpec("twitter_advanced_intel", ("handle",), twitter_advanced_intel, "identity", weight=2),
        ModuleSpec("snapchat_intel", ("handle",), snapchat_intel, "identity", weight=2),
        ModuleSpec("pinterest_deep_intel2", ("handle",), pinterest_deep_intel2, "identity", weight=2),
        ModuleSpec("recovery_probe", ("email",), recovery_probe, "exposure", weight=3),
        ModuleSpec("bio_dorks", ("name",), bio_dorks, "exposure", weight=2),
        ModuleSpec("chess_com", ("handle",), chess_com, "account"),
        ModuleSpec("lichess", ("handle",), lichess, "account"),
        ModuleSpec("codeberg", ("handle",), codeberg, "account"),
        ModuleSpec("devto", ("handle",), devto, "account"),
        ModuleSpec("gitlab", ("handle",), gitlab, "account"),
        ModuleSpec("dockerhub", ("handle",), dockerhub, "account"),
        ModuleSpec("steam", ("handle",), steam, "account"),
        ModuleSpec("namemc", ("handle",), namemc, "account"),
        ModuleSpec("ransomware", ("domain", "name"), ransomware, "breach"),
        ModuleSpec("crtsh", ("domain",), crtsh, "signal"),
        ModuleSpec("rdap", ("domain",), rdap_domain, "signal"),
        ModuleSpec("urlscan", ("domain",), urlscan, "signal"),
        ModuleSpec("internetdb", ("domain",), internetdb, "signal"),
        ModuleSpec("hackertarget", ("domain",), hackertarget, "signal"),
        ModuleSpec("wayback", ("domain", "handle", "email"), wayback, "exposure"),
        ModuleSpec("ahmia", ("email", "handle"), ahmia, "exposure"),
        ModuleSpec("naver", ("email", "handle", "domain", "name"), naver, "exposure", weight=5),
        ModuleSpec("brave", ("email", "handle", "domain", "name"), brave, "exposure", weight=2),
        ModuleSpec("yandex_reverse", ("image",), yandex_reverse, "exposure", weight=3),
        ModuleSpec("brave_dorks", ("email", "handle"), brave_dorks, "exposure", weight=3),
        ModuleSpec("searx", ("email", "handle"), searx, "exposure"),
        ModuleSpec("dorks", ("email", "handle"), dorks, "exposure"),
        ModuleSpec("social_dorks", ("handle",), social_dorks, "account", weight=2),
        ModuleSpec("wikidata", ("name", "handle"), wikidata, "record"),
        ModuleSpec("wikipedia", ("name", "handle"), wikipedia, "record"),
        ModuleSpec("companies_house", ("name",), companies_house, "record"),
        ModuleSpec("sec_fulltext", ("name",), sec_fulltext, "exposure", weight=2),
        ModuleSpec("opensanctions", ("name",), opensanctions, "record"),
        ModuleSpec("gleif", ("name", "domain"), gleif, "record"),
        ModuleSpec("orcid", ("name",), orcid, "record"),
        ModuleSpec("openalex", ("name",), openalex, "record"),
        ModuleSpec("semantic_scholar", ("name",), semantic_scholar, "record"),
        ModuleSpec("huggingface", ("handle", "email"), huggingface, "account"),
        ModuleSpec("gdelt", ("name", "handle"), gdelt, "exposure"),
        ModuleSpec("courtlistener", ("name",), courtlistener, "record", weight=5),
        # Social platform profile scrapers - run on confirmed handles
        ModuleSpec("instagram", ("handle",), instagram, "account", weight=3),
        ModuleSpec("twitter_profile", ("handle",), twitter_profile, "account", weight=3),
        ModuleSpec("tiktok_profile", ("handle",), tiktok_profile, "account", weight=2),
        ModuleSpec("telegram_profile", ("handle",), telegram_profile, "account", weight=2),
        ModuleSpec("youtube_profile", ("handle",), youtube_profile, "account", weight=2),
        ModuleSpec("reddit_profile", ("handle",), reddit_profile, "account", weight=2),
        ModuleSpec("twitch_profile", ("handle",), twitch_profile, "account", weight=1),
        ModuleSpec("pinterest_profile", ("handle",), pinterest_profile, "account", weight=1),
        # Any-URL scraper: profile URL given directly as seed
        ModuleSpec("scrape_url", ("url",), scrape_url, "identity", weight=3),
        # New arms: gaming, travel, music streaming, news/blog, tech community, identity, docs, lifestyle
        ModuleSpec("news_media_intel", ("handle",), news_media_intel, "account", weight=2),
        ModuleSpec("tech_community_intel", ("handle",), tech_community_intel, "identity", weight=2),
        ModuleSpec("identity_verification_intel", ("email",), identity_verification_intel, "identity", weight=2),
        ModuleSpec("document_sharing_intel", ("handle",), document_sharing_intel, "identity", weight=2),
        ModuleSpec("lifestyle_interest_intel", ("handle",), lifestyle_interest_intel, "identity", weight=2),
        # --- New 8 arms ---
        ModuleSpec("india_identity_intel_new", ("email", "handle"), india_identity_intel_new, "identity", weight=2),
        ModuleSpec("whatsapp_intel", ("phone",), whatsapp_intel, "identity", weight=2),
        ModuleSpec("phone_carrier_lookup", ("phone",), phone_carrier_lookup, "identity", weight=2),
        ModuleSpec("real_phone_finder", ("email",), real_phone_finder, "phone", weight=3),
        ModuleSpec("google_account_intel", ("email",), google_account_intel, "identity", weight=2),
        ModuleSpec("data_broker_intel", ("email",), data_broker_intel, "exposure", weight=3),
        ModuleSpec("pastebin_intel", ("email",), pastebin_intel, "exposure", weight=2),
        ModuleSpec("social_proof_intel", ("email", "handle"), social_proof_intel, "identity", weight=2),
        # New arms: replit, huggingface deep, opensea/web3, peerlist deep, matrix/fediverse, wattpad/fanfic, academic research, job history
        ModuleSpec("replit_intel", ("handle",), replit_intel, "identity", weight=2),
        ModuleSpec("huggingface_intel", ("handle",), huggingface_intel_deep, "identity", weight=2),
        ModuleSpec("opensea_web3_intel", ("handle",), opensea_web3_intel, "identity", weight=2),
        ModuleSpec("peerlist_intel", ("handle",), peerlist_intel_deep, "identity", weight=2),
        ModuleSpec("matrix_fediverse_intel", ("handle",), matrix_fediverse_intel, "identity", weight=2),
        ModuleSpec("wattpad_bookshelf_intel", ("handle",), wattpad_bookshelf_intel, "identity", weight=2),
        ModuleSpec("academic_research_intel", ("handle", "email"), academic_research_intel, "identity", weight=2),
        ModuleSpec("job_history_intel", ("handle", "email"), job_history_intel, "identity", weight=2),
        ModuleSpec("username_intelligence", ("handle",), username_intelligence, "identity", weight=2),
        # --- New 8 breach/phone intel modules ---
        ModuleSpec("dehashed_intel", ("email",), dehashed_intel, "breach", weight=2),
        ModuleSpec("intelx_intel", ("email",), intelx_intel, "breach", weight=2),
        ModuleSpec("breachdirectory_intel", ("email",), breachdirectory_intel, "breach", weight=1),
        ModuleSpec("truecaller_intel_new", ("phone",), truecaller_intel_new, "identity", weight=2),
        ModuleSpec("sync_me_intel", ("phone",), sync_me_intel, "identity", weight=2),
        ModuleSpec("callerid_intel", ("phone",), callerid_intel, "identity", weight=1),
        ModuleSpec("pipl_intel", ("email",), pipl_intel, "identity", weight=2),
        ModuleSpec("whitepages_phone_intel", ("phone",), whitepages_phone_intel, "identity", weight=2),
        # --- New 8 professional identity arms ---
        ModuleSpec("glassdoor_deep_intel", ("handle", "email"), glassdoor_deep_intel, "identity", weight=2),
        ModuleSpec("crunchbase_person_intel", ("handle",), crunchbase_person_intel, "identity", weight=2),
        ModuleSpec("angellist_intel", ("handle",), angellist_intel, "identity", weight=2),
        ModuleSpec("naukri_deep_intel", ("handle", "email"), naukri_deep_intel, "identity", weight=2),
        ModuleSpec("stackoverflow_deep_intel", ("handle",), stackoverflow_deep_intel, "identity", weight=2),
        ModuleSpec("producthunt_intel", ("handle",), producthunt_intel, "identity", weight=1),
        ModuleSpec("hashnode_intel", ("handle",), hashnode_intel, "identity", weight=1),
        ModuleSpec("dev_to_intel", ("handle",), dev_to_intel, "identity", weight=1),
        # --- New 10 social media deep intel arms ---
        ModuleSpec("discord_deep_intel", ("handle",), discord_deep_intel, "identity", weight=2),
        ModuleSpec("behance_intel", ("handle",), behance_intel, "identity", weight=1),
        ModuleSpec("substack_intel", ("handle",), substack_intel, "identity", weight=1),
        ModuleSpec("mastodon_intel", ("handle",), mastodon_intel, "account", weight=2),
        ModuleSpec("flickr_intel", ("handle",), flickr_intel, "identity", weight=1),
        ModuleSpec("vk_intel", ("handle",), vk_intel, "identity", weight=1),
        ModuleSpec("telegram_channel_intel", ("handle",), telegram_channel_intel, "account", weight=1),
        # --- New 8 platform arms: chess, spotify, steam, goodreads, strava, yelp, letterboxd, tripadvisor ---
        ModuleSpec("chess_gaming_intel", ("handle",), chess_gaming_intel, "identity", weight=1),
        ModuleSpec("spotify_deep_intel", ("handle",), spotify_deep_intel, "identity", weight=1),
        ModuleSpec("steam_gaming_intel", ("handle",), steam_gaming_intel, "identity", weight=1),
        ModuleSpec("strava_intel", ("handle",), strava_intel, "identity", weight=1),
        ModuleSpec("yelp_intel", ("handle",), yelp_intel, "identity", weight=1),
        ModuleSpec("tripadvisor_intel", ("handle",), tripadvisor_intel, "identity", weight=1),
        ModuleSpec("mega_account_check", ("handle",), mega_account_check, "account", weight=3),
        # --- 3 high-priority breach/dark-web arms ---
        ModuleSpec("darkweb_mention_intel", ("email",), darkweb_mention_intel, "breach", weight=2),
        ModuleSpec("credential_exposure_intel", ("email",), credential_exposure_intel, "breach", weight=2),
        ModuleSpec("paste_full_intel", ("email",), paste_full_intel, "breach", weight=1),
        # --- url_proof_enricher: confirms real profile URLs from email local-part ---
        ModuleSpec("url_proof_enricher", ("email",), url_proof_enricher, "account", weight=1),
        # --- dorking arms: Bing/DDG/Google/social dork engines ---
        ModuleSpec("bing_dork_engine", ("email",), bing_dork_engine, "exposure", weight=3),
        ModuleSpec("duckduckgo_dork", ("email",), duckduckgo_dork, "exposure", weight=3),
        ModuleSpec("google_dork", ("email",), google_dork, "exposure", weight=3),
        ModuleSpec("social_dork_deep", ("email", "handle"), social_dork_deep, "exposure", weight=2),
        ModuleSpec("dorks_aggregator", ("email",), dorks_aggregator, "exposure", weight=3),
        # --- New gaming platform arms ---
        ModuleSpec("riot_games", ("handle",), riot_games, "account", weight=1),
        ModuleSpec("battle_net", ("handle",), battle_net, "account", weight=1),
        ModuleSpec("epic_games", ("handle",), epic_games, "account", weight=1),
        ModuleSpec("ubisoft_connect", ("handle",), ubisoft_connect, "account", weight=1),
        ModuleSpec("gog_galaxy", ("handle",), gog_galaxy, "account", weight=1),
        ModuleSpec("itch_io_deep", ("handle",), itch_io_deep, "account", weight=1),
        ModuleSpec("faceit_deep", ("handle",), faceit_deep, "account", weight=1),
        ModuleSpec("chess_deep", ("handle",), chess_deep, "account", weight=1),
        ModuleSpec("speedrun_com", ("handle",), speedrun_com, "account", weight=1),
        ModuleSpec("gamertag_lookup", ("handle",), gamertag_lookup, "account", weight=1),
        # --- New fitness / health arms ---
        ModuleSpec("strava_athlete", ("handle",), strava_athlete, "account", weight=1),
        ModuleSpec("garmin_connect", ("handle",), garmin_connect, "account", weight=1),
        ModuleSpec("mapmyrun", ("handle",), mapmyrun, "account", weight=1),
        ModuleSpec("alltrails", ("handle",), alltrails, "account", weight=1),
        ModuleSpec("polarsteps", ("handle",), polarsteps, "account", weight=1),
        ModuleSpec("wikiloc", ("handle",), wikiloc, "account", weight=1),
        ModuleSpec("couchsurfing", ("handle",), couchsurfing, "account", weight=1),
        # --- New entertainment tracking arms ---
        ModuleSpec("goodreads", ("handle",), goodreads, "account", weight=1),
        ModuleSpec("letterboxd", ("handle",), letterboxd, "account", weight=1),
        ModuleSpec("trakt_tv", ("handle",), trakt_tv, "account", weight=1),
        ModuleSpec("simkl", ("handle",), simkl, "account", weight=1),
        ModuleSpec("myanimelist", ("handle",), myanimelist, "account", weight=1),
        ModuleSpec("tripadvisor_profile", ("handle",), tripadvisor_profile, "account", weight=1),
        # --- New developer registry arms ---
        ModuleSpec("cargo_crates", ("handle",), cargo_crates, "account", weight=1),
        ModuleSpec("nuget_profile", ("handle",), nuget_profile, "account", weight=1),
        ModuleSpec("rubygems", ("handle",), rubygems, "account", weight=1),
        ModuleSpec("hex_pm", ("handle",), hex_pm, "account", weight=1),
        ModuleSpec("packagist", ("handle",), packagist, "account", weight=1),
        # --- New social platform arms ---
        ModuleSpec("producthunt", ("handle",), producthunt, "account", weight=1),
        ModuleSpec("indiehackers", ("handle",), indiehackers, "account", weight=1),
        ModuleSpec("angel_co", ("handle",), angel_co, "account", weight=1),
        ModuleSpec("wellfound", ("handle",), wellfound, "account", weight=1),
        ModuleSpec("mastodon_social", ("handle",), mastodon_social, "account", weight=1),
        ModuleSpec("bluesky_deep_v2", ("handle",), bluesky_deep_v2, "account", weight=1),
        ModuleSpec("threads_deep", ("handle",), threads_deep, "account", weight=1),
        ModuleSpec("bereal_profile", ("handle",), bereal_profile, "account", weight=1),
        ModuleSpec("vsco", ("handle",), vsco, "account", weight=1),
        ModuleSpec("tumblr_deep", ("handle",), tumblr_deep, "account", weight=1),
        ModuleSpec("deviantart_deep", ("handle",), deviantart_deep, "account", weight=1),
        ModuleSpec("artstation_deep", ("handle",), artstation_deep, "account", weight=1),
        # --- New creator economy arms ---
        ModuleSpec("behance_deep", ("handle",), behance_deep, "account", weight=1),
        ModuleSpec("dribbble_deep", ("handle",), dribbble_deep, "account", weight=1),
        ModuleSpec("fiverr_deep", ("handle",), fiverr_deep, "account", weight=1),
        ModuleSpec("upwork_deep", ("handle",), upwork_deep, "account", weight=1),
        ModuleSpec("etsy_shop", ("handle",), etsy_shop, "account", weight=1),
        ModuleSpec("redbubble", ("handle",), redbubble, "account", weight=1),
        ModuleSpec("patreon_deep", ("handle",), patreon_deep, "account", weight=1),
        ModuleSpec("ko_fi", ("handle",), ko_fi, "account", weight=1),
        ModuleSpec("buymeacoffee", ("handle",), buymeacoffee, "account", weight=1),
        ModuleSpec("gumroad", ("handle",), gumroad, "account", weight=1),
        ModuleSpec("substack_deep", ("handle",), substack_deep, "account", weight=1),
        ModuleSpec("ghost_blog", ("handle",), ghost_blog, "account", weight=1),
        # --- New music platform arms ---
        ModuleSpec("soundcloud_deep", ("handle",), soundcloud_deep, "account", weight=1),
        ModuleSpec("audiomack", ("handle",), audiomack, "account", weight=1),
        ModuleSpec("jamendo", ("handle",), jamendo, "account", weight=1),
        ModuleSpec("musescore", ("handle",), musescore, "account", weight=1),
        ModuleSpec("bandlab", ("handle",), bandlab, "account", weight=1),
        # --- New crypto / NFT arms ---
        ModuleSpec("etherscan_ens", ("handle",), etherscan_ens, "account", weight=1),
        ModuleSpec("opensea", ("handle",), opensea, "account", weight=1),
        ModuleSpec("rarible", ("handle",), rarible, "account", weight=1),
        # --- New regional / fediverse arms ---
        ModuleSpec("vk_deep", ("handle",), vk_deep, "account", weight=1),
        ModuleSpec("rumble_deep", ("handle",), rumble_deep, "account", weight=1),
        ModuleSpec("odysee_deep", ("handle",), odysee_deep, "account", weight=1),
        ModuleSpec("kick_deep", ("handle",), kick_deep, "account", weight=1),
        ModuleSpec("minds_deep", ("handle",), minds_deep, "account", weight=1),
        ModuleSpec("mewe_deep", ("handle",), mewe_deep, "account", weight=1),
        ModuleSpec("diaspora_deep", ("handle",), diaspora_deep, "account", weight=1),
        ModuleSpec("pixelfed_deep", ("handle",), pixelfed_deep, "account", weight=1),
        ModuleSpec("peertube_deep", ("handle",), peertube_deep, "account", weight=1),
        ModuleSpec("lemmy_deep", ("handle",), lemmy_deep, "account", weight=1),
        ModuleSpec("kbin_deep", ("handle",), kbin_deep, "account", weight=1),
        # --- New dating platform arms ---
        ModuleSpec("okcupid_deep", ("handle",), okcupid_deep, "account", weight=1),
        ModuleSpec("zoosk_deep", ("handle",), zoosk_deep, "account", weight=1),
        ModuleSpec("plenty_of_fish", ("handle",), plenty_of_fish, "account", weight=1),
        ModuleSpec("match_deep", ("handle",), match_deep, "account", weight=1),
        # --- New food / lifestyle arms ---
        ModuleSpec("yelp_deep", ("handle",), yelp_deep, "account", weight=1),
        ModuleSpec("untappd_deep", ("handle",), untappd_deep, "account", weight=1),
        ModuleSpec("vivino_deep", ("handle",), vivino_deep, "account", weight=1),
        ModuleSpec("ratebeer_deep", ("handle",), ratebeer_deep, "account", weight=1),
        ModuleSpec("strava_club", ("handle",), strava_club, "account", weight=1),
        # --- New professional platform arms ---
        ModuleSpec("xing_profile", ("handle",), xing_profile, "account", weight=1),
        ModuleSpec("researchgate_deep", ("handle",), researchgate_deep, "account", weight=1),
        ModuleSpec("academia_edu", ("handle",), academia_edu, "account", weight=1),
        ModuleSpec("speakerdeck_deep", ("handle",), speakerdeck_deep, "account", weight=1),
        ModuleSpec("sessionize_deep", ("handle",), sessionize_deep, "account", weight=1),
        ModuleSpec("slideshare_deep", ("handle",), slideshare_deep, "account", weight=1),
        ModuleSpec("about_me_deep", ("handle",), about_me_deep, "account", weight=1),
        ModuleSpec("gravatar_profile", ("handle",), gravatar_profile, "account", weight=1),
        # --- New 70-arm batch ---
        ModuleSpec("crates_io_deep", ("handle",), crates_io_deep, "account", weight=1),
        ModuleSpec("nuget_gallery", ("handle",), nuget_gallery, "account", weight=1),
        ModuleSpec("rubygems_deep", ("handle",), rubygems_deep, "account", weight=1),
        ModuleSpec("hex_packages", ("handle",), hex_packages, "identity", weight=1),
        ModuleSpec("maven_central", ("handle",), maven_central, "account", weight=1),
        ModuleSpec("conda_forge", ("handle",), conda_forge, "account", weight=1),
        ModuleSpec("pub_dev", ("handle",), pub_dev, "account", weight=1),
        ModuleSpec("coursera_profile", ("handle",), coursera_profile, "account", weight=1),
        ModuleSpec("edx_profile", ("handle",), edx_profile, "account", weight=1),
        ModuleSpec("udemy_profile", ("handle",), udemy_profile, "account", weight=1),
        ModuleSpec("khan_academy", ("handle",), khan_academy, "account", weight=1),
        ModuleSpec("duolingo_profile", ("handle",), duolingo_profile, "account", weight=1),
        ModuleSpec("codecademy_profile", ("handle",), codecademy_profile, "account", weight=1),
        ModuleSpec("codewars_profile", ("handle",), codewars_profile, "account", weight=1),
        ModuleSpec("exercism_profile", ("handle",), exercism_profile, "account", weight=1),
        ModuleSpec("brilliant_org", ("handle",), brilliant_org, "account", weight=1),
        ModuleSpec("pluralsight_profile", ("handle",), pluralsight_profile, "account", weight=1),
        ModuleSpec("opensea_profile", ("handle",), opensea_profile, "account", weight=1),
        ModuleSpec("rarible_user", ("handle",), rarible_user, "account", weight=1),
        ModuleSpec("foundation_app", ("handle",), foundation_app, "account", weight=1),
        ModuleSpec("zora_profile", ("handle",), zora_profile, "account", weight=1),
        ModuleSpec("lens_protocol", ("handle",), lens_protocol, "account", weight=1),
        ModuleSpec("farcaster_profile", ("handle",), farcaster_profile, "account", weight=1),
        ModuleSpec("coinmarketcap_user", ("handle",), coinmarketcap_user, "account", weight=1),
        ModuleSpec("etherscan_ens_deep", ("handle",), etherscan_ens_new, "identity", weight=1),
        ModuleSpec("artfol_profile", ("handle",), artfol_profile, "account", weight=1),
        ModuleSpec("cara_app", ("handle",), cara_app, "account", weight=1),
        ModuleSpec("newgrounds_user", ("handle",), newgrounds_user, "account", weight=1),
        ModuleSpec("inkblot_art", ("handle",), inkblot_art, "account", weight=1),
        ModuleSpec("redbubble_deep", ("handle",), redbubble_deep, "account", weight=1),
        ModuleSpec("society6_shop", ("handle",), society6_shop, "account", weight=1),
        ModuleSpec("zazzle_shop", ("handle",), zazzle_shop, "account", weight=1),
        ModuleSpec("spreadshirt", ("handle",), spreadshirt, "account", weight=1),
        ModuleSpec("toptal_profile", ("handle",), toptal_profile, "account", weight=1),
        ModuleSpec("hired_profile", ("handle",), hired_profile, "account", weight=1),
        ModuleSpec("contra_profile", ("handle",), contra_profile, "account", weight=1),
        ModuleSpec("malt_profile", ("handle",), malt_profile, "account", weight=1),
        ModuleSpec("coroflot_profile", ("handle",), coroflot_profile, "account", weight=1),
        ModuleSpec("designhill_designer", ("handle",), designhill_designer, "account", weight=1),
        ModuleSpec("ign_user", ("handle",), ign_user, "account", weight=1),
        ModuleSpec("gamespot_user", ("handle",), gamespot_user, "account", weight=1),
        ModuleSpec("destructoid_user", ("handle",), destructoid_user, "account", weight=1),
        ModuleSpec("backloggd", ("handle",), backloggd, "account", weight=1),
        ModuleSpec("howlongtobeat", ("handle",), howlongtobeat, "account", weight=1),
        ModuleSpec("giantbomb_user", ("handle",), giantbomb_user, "account", weight=1),
        ModuleSpec("raptr_profile", ("handle",), raptr_profile, "account", weight=1),
        ModuleSpec("exophase", ("handle",), exophase, "account", weight=1),
        ModuleSpec("psn_profiles_deep", ("handle",), psn_profiles_deep, "account", weight=1),
        ModuleSpec("truetrophies", ("handle",), truetrophies, "account", weight=1),
        ModuleSpec("trueachievements", ("handle",), trueachievements, "account", weight=1),
        ModuleSpec("retroachievements", ("handle",), retroachievements, "account", weight=1),
        ModuleSpec("setlist_fm", ("handle",), setlist_fm, "account", weight=1),
        ModuleSpec("discogs_profile", ("handle",), discogs_profile, "account", weight=1),
        ModuleSpec("rateyourmusic", ("handle",), rateyourmusic, "account", weight=1),
        ModuleSpec("musicbrainz_user", ("handle",), musicbrainz_user, "account", weight=1),
        ModuleSpec("allmusic_artist", ("handle",), allmusic_artist, "account", weight=1),
        ModuleSpec("genius_user", ("handle",), genius_user, "account", weight=1),
        ModuleSpec("yelp_user", ("handle",), yelp_user, "account", weight=1),
        ModuleSpec("foursquare_user", ("handle",), foursquare_user, "account", weight=1),
        ModuleSpec("zomato_user", ("handle",), zomato_user, "account", weight=1),
        ModuleSpec("tripadvisor_member", ("handle",), tripadvisor_member, "account", weight=1),
        ModuleSpec("airbnb_user", ("handle",), airbnb_user, "account", weight=1),
        ModuleSpec("about_me_profile", ("handle",), about_me_profile, "account", weight=1),
        ModuleSpec("linktree_deep", ("handle",), linktree_deep, "account", weight=1),
        ModuleSpec("taplink", ("handle",), taplink, "account", weight=1),
        ModuleSpec("carrd_site", ("handle",), carrd_site, "account", weight=1),
        ModuleSpec("notion_public", ("handle",), notion_public, "account", weight=1),
        ModuleSpec("bio_link", ("handle",), bio_link, "account", weight=1),
        ModuleSpec("beacons_ai", ("handle",), beacons_ai, "account", weight=1),
        ModuleSpec("milkshake_app", ("handle",), milkshake_app, "account", weight=1),
        # --- New job board arms ---
        ModuleSpec("indeed_profile", ("handle",), indeed_profile, "account", weight=1),
        ModuleSpec("ziprecruiter_profile", ("handle",), ziprecruiter_profile, "account", weight=1),
        ModuleSpec("careerbuilder_profile", ("handle",), careerbuilder_profile, "account", weight=1),
        ModuleSpec("monster_profile", ("handle",), monster_profile, "account", weight=1),
        ModuleSpec("dice_profile", ("handle",), dice_profile, "account", weight=1),
        ModuleSpec("simplyhired_profile", ("handle",), simplyhired_profile, "account", weight=1),
        ModuleSpec("lemon_io_profile", ("handle",), lemon_io_profile, "account", weight=1),
        ModuleSpec("braintrust_profile", ("handle",), braintrust_profile, "account", weight=1),
        ModuleSpec("gun_io_profile", ("handle",), gun_io_profile, "account", weight=1),
        ModuleSpec("remoteok_profile", ("handle",), remoteok_profile, "account", weight=1),
        ModuleSpec("weworkremotely_profile", ("handle",), weworkremotely_profile, "account", weight=1),
        ModuleSpec("flexjobs_profile", ("handle",), flexjobs_profile, "account", weight=1),
        ModuleSpec("powertofly_profile", ("handle",), powertofly_profile, "account", weight=1),
        ModuleSpec("authentic_jobs_profile", ("handle",), authentic_jobs_profile, "account", weight=1),
        ModuleSpec("jooble_profile", ("handle",), jooble_profile, "account", weight=1),
        # --- New freelance platform arms ---
        ModuleSpec("freelancer_com_profile", ("handle",), freelancer_com_profile, "account", weight=1),
        ModuleSpec("designcrowd_profile", ("handle",), designcrowd_profile, "account", weight=1),
        ModuleSpec("themeforest_profile", ("handle",), themeforest_profile, "account", weight=1),
        ModuleSpec("creativemarket_profile", ("handle",), creativemarket_profile, "account", weight=1),
        ModuleSpec("microverse_profile", ("handle",), microverse_profile, "account", weight=1),
        ModuleSpec("workingnotworking_profile", ("handle",), workingnotworking_profile, "account", weight=1),
        ModuleSpec("codecanyon_profile", ("handle",), codecanyon_profile, "account", weight=1),
        ModuleSpec("graphicriver_profile", ("handle",), graphicriver_profile, "account", weight=1),
        ModuleSpec("envato_elements_profile", ("handle",), envato_elements_profile, "account", weight=1),
        ModuleSpec("solidgigs_profile", ("handle",), solidgigs_profile, "account", weight=1),
        ModuleSpec("truelancer_profile", ("handle",), truelancer_profile, "account", weight=1),
        ModuleSpec("hirable_profile", ("handle",), hirable_profile, "account", weight=1),
        # --- Sports analytics, maker/DIY, tabletop gaming, automotive arms ---
        ModuleSpec("maker_diy_intel", ("handle",), maker_diy_intel, "account", weight=2),
        ModuleSpec("tabletop_gaming_intel", ("handle",), tabletop_gaming_intel, "account", weight=2),
        ModuleSpec("car_automotive_intel", ("handle",), car_automotive_intel, "account", weight=2),
        # --- Journalism / news CMS arms (journalism_news_intel.py) ---
        ModuleSpec("wordpress_author_intel", ("handle",), wordpress_author_intel, "account", weight=1),
        ModuleSpec("blogger_profile_intel", ("handle",), blogger_profile_intel, "account", weight=1),
        ModuleSpec("typepad_intel", ("handle",), typepad_intel, "account", weight=1),
        ModuleSpec("tumblr_news_intel", ("handle",), tumblr_news_intel, "account", weight=1),
        ModuleSpec("squarespace_intel", ("handle",), squarespace_intel, "account", weight=1),
        ModuleSpec("weebly_intel", ("handle",), weebly_intel, "account", weight=1),
        ModuleSpec("wix_intel", ("handle",), wix_intel, "account", weight=1),
        ModuleSpec("wordpress_org_intel", ("handle",), wordpress_org_intel, "account", weight=1),
        ModuleSpec("drupal_org_intel", ("handle",), drupal_org_intel, "account", weight=1),
        ModuleSpec("joomla_ext_intel", ("handle",), joomla_ext_intel, "account", weight=1),
        # --- Podcast platform additions (podcast_platforms_intel.py) ---
        ModuleSpec("listennotes_intel", ("handle",), listennotes_intel, "account", weight=1),
        ModuleSpec("podbean_intel", ("handle",), podbean_intel, "account", weight=1),
        ModuleSpec("buzzsprout_intel", ("handle",), buzzsprout_intel, "account", weight=1),
        ModuleSpec("transistor_fm_intel", ("handle",), transistor_fm_intel, "account", weight=1),
        ModuleSpec("simplecast_intel", ("handle",), simplecast_intel, "account", weight=1),
        ModuleSpec("podomatic_intel", ("handle",), podomatic_intel, "account", weight=1),
        # --- Newsletter platform additions (newsletter_intel.py) ---
        ModuleSpec("ghost_newsletter_intel", ("handle",), ghost_newsletter_intel, "account", weight=1),
        ModuleSpec("revue_newsletter_intel", ("handle",), revue_newsletter_intel, "account", weight=1),
        ModuleSpec("beehiiv_at_intel", ("handle",), beehiiv_at_intel, "account", weight=1),
        ModuleSpec("convertkit_creator_intel", ("handle",), convertkit_creator_intel, "account", weight=1),
        ModuleSpec("mailchimp_archive_intel", ("handle",), mailchimp_archive_intel, "account", weight=1),
        ModuleSpec("constantcontact_intel", ("handle",), constantcontact_intel, "account", weight=1),
        # --- Media / press arms (media_press_intel.py) ---
        ModuleSpec("medium_pub_intel", ("handle",), medium_pub_intel, "account", weight=1),
        ModuleSpec("muck_rack_intel", ("handle",), muck_rack_intel, "account", weight=1),
        ModuleSpec("journalism_co_uk_intel", ("handle",), journalism_co_uk_intel, "account", weight=1),
        ModuleSpec("columbia_jr_intel", ("handle",), columbia_jr_intel, "account", weight=1),
        ModuleSpec("the_intercept_intel", ("handle",), the_intercept_intel, "account", weight=1),
        ModuleSpec("vice_author_intel", ("handle",), vice_author_intel, "account", weight=1),
        ModuleSpec("buzzfeed_author_intel", ("handle",), buzzfeed_author_intel, "account", weight=1),
        ModuleSpec("vox_author_intel", ("handle",), vox_author_intel, "account", weight=1),
        ModuleSpec("verge_author_intel", ("handle",), verge_author_intel, "account", weight=1),
        ModuleSpec("techcrunch_author_intel", ("handle",), techcrunch_author_intel, "account", weight=1),
        # --- archive_web_intel.py: 15 web archive & corporate registry arms ---
        ModuleSpec("wayback_machine_intel", ("handle",), wayback_machine_intel, "account", weight=1),
        ModuleSpec("wayback_snapshots_intel", ("handle",), wayback_snapshots_intel, "account", weight=1),
        ModuleSpec("archive_today_intel", ("handle",), archive_today_intel, "account", weight=1),
        ModuleSpec("cachedview_intel", ("handle",), cachedview_intel, "account", weight=1),
        ModuleSpec("timetravel_mementos_intel", ("handle",), timetravel_mementos_intel, "account", weight=1),
        ModuleSpec("googlecache_intel", ("handle",), googlecache_intel, "account", weight=1),
        ModuleSpec("archive_org_account_intel", ("handle",), archive_org_account_intel, "account", weight=1),
        ModuleSpec("opencorporates_intel", ("handle",), opencorporates_intel, "account", weight=1),
        ModuleSpec("northdata_intel", ("handle",), northdata_intel, "account", weight=1),
        ModuleSpec("corpwatch_intel", ("handle",), corpwatch_intel, "account", weight=1),
        ModuleSpec("bbb_intel", ("handle",), bbb_intel, "account", weight=1),
        ModuleSpec("yelp_biz_intel", ("handle",), yelp_biz_intel, "account", weight=1),
        ModuleSpec("google_my_business_intel", ("handle",), google_my_business_intel, "account", weight=1),
        ModuleSpec("foursquare_venue_intel", ("handle",), foursquare_venue_intel, "account", weight=1),
        ModuleSpec("tripadvisor_biz_intel", ("handle",), tripadvisor_biz_intel, "account", weight=1),
        # --- opsec_exposure_intel.py: 15 OPSEC / digital exposure arms ---
        ModuleSpec("google_footprint_intel", ("handle",), google_footprint_intel, "exposure", weight=1),
        ModuleSpec("bing_footprint_intel", ("handle",), bing_footprint_intel, "exposure", weight=1),
        ModuleSpec("duckduckgo_footprint_intel", ("handle",), duckduckgo_footprint_intel, "exposure", weight=1),
        ModuleSpec("web_mentions_intel", ("handle",), web_mentions_intel, "exposure", weight=1),
        ModuleSpec("pastebin_search_intel", ("handle",), pastebin_search_intel, "exposure", weight=1),
        ModuleSpec("scribd_intel", ("handle",), scribd_intel, "account", weight=1),
        ModuleSpec("slideshare_deep_intel", ("handle",), slideshare_deep_intel, "account", weight=1),
        ModuleSpec("google_docs_intel", ("handle",), google_docs_intel, "exposure", weight=1),
        ModuleSpec("dropbox_intel", ("handle",), dropbox_intel, "exposure", weight=1),
        ModuleSpec("box_intel", ("handle",), box_intel, "exposure", weight=1),
        ModuleSpec("onedrive_intel", ("handle",), onedrive_intel, "exposure", weight=1),
        ModuleSpec("gist_search_intel", ("handle",), gist_search_intel, "account", weight=1),
        ModuleSpec("codepen_intel", ("handle",), codepen_intel, "account", weight=1),
        ModuleSpec("jsfiddle_intel", ("handle",), jsfiddle_intel, "account", weight=1),
        ModuleSpec("repl_it_intel", ("handle",), repl_it_intel, "account", weight=1),
        # --- google_workspace_intel.py: 15 Google ecosystem arms ---
        ModuleSpec("google_plus_intel", ("handle",), google_plus_intel, "account", weight=1),
        ModuleSpec("google_scholar_intel", ("handle",), google_scholar_intel, "account", weight=1),
        ModuleSpec("youtube_channel_intel", ("handle",), youtube_channel_intel, "account", weight=1),
        ModuleSpec("google_maps_intel", ("handle",), google_maps_intel, "account", weight=1),
        ModuleSpec("google_play_deep", ("handle",), google_play_deep, "account", weight=1),
        ModuleSpec("gmail_check_intel", ("handle",), gmail_check_intel, "account", weight=1),
        ModuleSpec("google_calendar_intel", ("handle",), google_calendar_intel, "account", weight=1),
        ModuleSpec("google_sites_intel", ("handle",), google_sites_intel, "account", weight=1),
        ModuleSpec("blogger_intel", ("handle",), blogger_intel, "account", weight=1),
        ModuleSpec("google_groups_intel", ("handle",), google_groups_intel, "account", weight=1),
        ModuleSpec("picasa_intel", ("handle",), picasa_intel, "account", weight=1),
        ModuleSpec("google_classroom_intel", ("handle",), google_classroom_intel, "account", weight=1),
        ModuleSpec("google_meet_intel", ("handle",), google_meet_intel, "account", weight=1),
        ModuleSpec("google_drive_intel", ("handle",), google_drive_intel, "account", weight=1),
        ModuleSpec("google_myactivity_intel", ("handle",), google_myactivity_intel, "account", weight=1),
        # --- breach_monitor_intel.py: 15 breach detection arms ---
        ModuleSpec("dehashed_intel", ("email",), dehashed_intel, "exposure", weight=2),
        ModuleSpec("leakcheck_intel", ("email",), leakcheck_intel, "exposure", weight=2),
        ModuleSpec("spycloud_intel", ("email",), spycloud_intel, "exposure", weight=2),
        ModuleSpec("hashes_org_intel", ("email",), hashes_org_intel, "exposure", weight=2),
        ModuleSpec("breachcompilation_intel", ("email",), breachcompilation_intel, "exposure", weight=2),
        ModuleSpec("intelx_intel", ("email", "handle"), intelx_intel, "exposure", weight=2),
        ModuleSpec("leak_lookup_intel", ("email",), leak_lookup_intel, "exposure", weight=2),
        ModuleSpec("weleakinfo_intel", ("email",), weleakinfo_intel, "exposure", weight=2),
        ModuleSpec("snusbase_intel", ("email",), snusbase_intel, "exposure", weight=2),
        ModuleSpec("hashibi_intel", ("email",), hashibi_intel, "exposure", weight=2),
        ModuleSpec("breach_directory_intel", ("email", "handle"), breach_directory_intel, "exposure", weight=2),
        ModuleSpec("ghostproject_intel", ("email",), ghostproject_intel, "exposure", weight=2),
        ModuleSpec("h8mail_intel", ("email",), h8mail_intel, "exposure", weight=2),
        ModuleSpec("databreach_intel", ("email", "domain"), databreach_intel, "exposure", weight=2),
        ModuleSpec("leakix_intel", ("email", "domain"), leakix_intel, "exposure", weight=2),
        # --- threat_intel.py: 15 new threat intelligence arms ---
        ModuleSpec("alienvault_otx_intel", ("email", "domain"), alienvault_otx_intel, "exposure", weight=2),
        ModuleSpec("abuseipdb_intel", ("ip",), abuseipdb_intel, "exposure", weight=2),
        ModuleSpec("phishtank_intel", ("domain", "email"), phishtank_intel, "exposure", weight=2),
        ModuleSpec("google_safe_browsing_intel", ("domain", "email"), google_safe_browsing_intel, "exposure", weight=2),
        ModuleSpec("virustotal_hash_intel", ("domain", "email"), virustotal_hash_intel, "exposure", weight=2),
        ModuleSpec("threatcrowd_intel", ("email", "domain"), threatcrowd_intel, "exposure", weight=2),
        ModuleSpec("censys_intel", ("domain", "email", "ip"), censys_intel, "exposure", weight=2),
        ModuleSpec("ipinfo_intel", ("ip",), ipinfo_intel, "signal", weight=2),
        ModuleSpec("maxmind_intel", ("ip",), maxmind_intel, "signal", weight=2),
        ModuleSpec("ipqualityscore_intel", ("ip",), ipqualityscore_intel, "exposure", weight=2),
        ModuleSpec("fraud_labs_intel", ("ip",), fraud_labs_intel, "signal", weight=2),
        ModuleSpec("apivoid_intel", ("ip",), apivoid_intel, "exposure", weight=2),
        ModuleSpec("blocklist_de_intel", ("ip",), blocklist_de_intel, "exposure", weight=2),
        ModuleSpec("spamhaus_intel", ("ip",), spamhaus_intel, "exposure", weight=2),
        ModuleSpec("mxtoolbox_intel", ("domain", "email", "ip"), mxtoolbox_intel, "exposure", weight=2),
        # --- influencer_analytics_intel.py: 15 influencer analytics arms ---
        ModuleSpec("socialblade_intel", ("handle",), socialblade_intel, "account", weight=1),
        ModuleSpec("socialblade_twitter_intel", ("handle",), socialblade_twitter_intel, "account", weight=1),
        ModuleSpec("socialblade_instagram_intel", ("handle",), socialblade_instagram_intel, "account", weight=1),
        ModuleSpec("socialblade_tiktok_intel", ("handle",), socialblade_tiktok_intel, "account", weight=1),
        ModuleSpec("hypeauditor_intel", ("handle",), hypeauditor_intel, "account", weight=1),
        ModuleSpec("not_just_analytics_intel", ("handle",), not_just_analytics_intel, "account", weight=1),
        ModuleSpec("influencermarketinghub_intel", ("handle",), influencermarketinghub_intel, "account", weight=1),
        ModuleSpec("klear_intel", ("handle",), klear_intel, "account", weight=1),
        ModuleSpec("traackr_intel", ("handle",), traackr_intel, "account", weight=1),
        ModuleSpec("modash_intel", ("handle",), modash_intel, "account", weight=1),
        ModuleSpec("phlanx_intel", ("handle",), phlanx_intel, "account", weight=1),
        ModuleSpec("followerwonk_intel", ("handle",), followerwonk_intel, "account", weight=1),
        ModuleSpec("tweetreach_intel", ("handle",), tweetreach_intel, "account", weight=1),
        ModuleSpec("mention_intel", ("handle",), mention_intel, "account", weight=1),
        ModuleSpec("brand24_intel", ("handle",), brand24_intel, "account", weight=1),
        # --- content_creator_intel.py: 15 content creator arms ---
        ModuleSpec("creator_economy_intel", ("handle",), creator_economy_intel_v2, "account", weight=1),
        ModuleSpec("gumroad_intel", ("handle",), gumroad_intel_v2, "account", weight=1),
        ModuleSpec("stan_store_intel", ("handle",), stan_store_intel, "account", weight=1),
        ModuleSpec("fourthwall_intel", ("handle",), fourthwall_intel, "account", weight=1),
        ModuleSpec("whop_intel", ("handle",), whop_intel, "account", weight=1),
        ModuleSpec("circle_so_intel", ("handle",), circle_so_intel, "account", weight=1),
        ModuleSpec("kajabi_intel", ("handle",), kajabi_intel, "account", weight=1),
        ModuleSpec("teachable_intel", ("handle",), teachable_intel, "account", weight=1),
        ModuleSpec("thinkific_intel", ("handle",), thinkific_intel, "account", weight=1),
        ModuleSpec("podia_intel", ("handle",), podia_intel, "account", weight=1),
        ModuleSpec("mighty_networks_intel", ("handle",), mighty_networks_intel, "account", weight=1),
        ModuleSpec("discourse_intel", ("handle",), discourse_intel, "account", weight=1),
        ModuleSpec("substack_deep_intel", ("handle",), substack_deep_intel, "account", weight=1),
        ModuleSpec("ghost_deep_intel", ("handle",), ghost_deep_intel, "account", weight=1),
        ModuleSpec("beehiiv_deep_intel", ("handle",), beehiiv_deep_intel, "account", weight=1),
        # --- sports_esports_intel.py: 15 sports and esports arms ---
        ModuleSpec("mlb_intel", ("handle",), mlb_intel, "account", weight=1),
        ModuleSpec("nfl_intel", ("handle",), nfl_intel, "account", weight=1),
        ModuleSpec("nba_intel", ("handle",), nba_intel, "account", weight=1),
        ModuleSpec("espn_intel", ("handle",), espn_intel, "account", weight=1),
        ModuleSpec("sofascore_intel", ("handle",), sofascore_intel, "account", weight=1),
        ModuleSpec("whoscored_intel", ("handle",), whoscored_intel, "account", weight=1),
        ModuleSpec("transfermarkt_intel", ("handle",), transfermarkt_intel, "account", weight=1),
        ModuleSpec("sportsreference_intel", ("handle",), sportsreference_intel, "account", weight=1),
        ModuleSpec("liquipedia_intel", ("handle",), liquipedia_intel, "account", weight=1),
        ModuleSpec("vlr_gg_intel", ("handle",), vlr_gg_intel, "account", weight=1),
        ModuleSpec("hltv_intel", ("handle",), hltv_intel, "account", weight=1),
        ModuleSpec("aoeelo_intel", ("handle",), aoeelo_intel, "account", weight=1),
        ModuleSpec("chess_speed_intel", ("handle",), chess_speed_intel, "account", weight=1),
        ModuleSpec("esportsearnings_intel", ("handle",), esportsearnings_intel, "account", weight=1),
        ModuleSpec("gamersrdy_intel", ("handle",), gamersrdy_intel, "account", weight=1),
        # --- indian_platforms_intel.py: 15 India-specific platform arms ---
        ModuleSpec("moj_intel", ("handle",), moj_intel, "account", weight=1),
        ModuleSpec("josh_intel", ("handle",), josh_intel, "account", weight=1),
        ModuleSpec("sharechat_intel", ("handle",), sharechat_intel, "account", weight=1),
        ModuleSpec("koo_intel", ("handle",), koo_intel, "account", weight=1),
        ModuleSpec("naukri_intel", ("handle",), naukri_intel, "identity", weight=2),
        ModuleSpec("shine_intel", ("handle",), shine_intel, "identity", weight=2),
        ModuleSpec("acres_99_intel", ("handle",), acres_99_intel, "identity", weight=1),
        ModuleSpec("magicbricks_intel", ("handle",), magicbricks_intel, "identity", weight=1),
        ModuleSpec("flipkart_profile_intel", ("handle",), flipkart_profile_intel, "account", weight=1),
        ModuleSpec("meesho_intel", ("handle",), meesho_intel, "account", weight=1),
        ModuleSpec("snapdeal_intel", ("handle",), snapdeal_intel, "account", weight=1),
        ModuleSpec("zomato_profile_intel", ("handle",), zomato_profile_intel, "account", weight=1),
        ModuleSpec("swiggy_intel", ("handle",), swiggy_intel, "account", weight=1),
        ModuleSpec("paytm_intel", ("handle",), paytm_intel, "account", weight=1),
        ModuleSpec("phonepe_intel", ("handle",), phonepe_intel, "account", weight=1),
        # --- chinese_platforms_intel.py: 15 Chinese/Asian platform arms ---
        ModuleSpec("weibo_deep_intel", ("handle",), weibo_deep_intel, "account", weight=1),
        ModuleSpec("wechat_intel", ("handle",), wechat_intel, "account", weight=1),
        ModuleSpec("bilibili_intel", ("handle",), bilibili_intel, "account", weight=2),
        ModuleSpec("douyin_intel", ("handle",), douyin_intel, "account", weight=1),
        ModuleSpec("zhihu_intel", ("handle",), zhihu_intel, "account", weight=1),
        ModuleSpec("tiktok_global_intel", ("handle",), tiktok_global_intel, "account", weight=2),
        ModuleSpec("xhs_intel", ("handle",), xhs_intel, "account", weight=1),
        ModuleSpec("kuaishou_intel", ("handle",), kuaishou_intel, "account", weight=1),
        ModuleSpec("line_deep_intel", ("handle",), line_deep_intel, "account", weight=1),
        ModuleSpec("kakao_intel", ("handle",), kakao_intel, "account", weight=1),
        ModuleSpec("naver_blog_intel", ("handle",), naver_blog_intel, "account", weight=1),
        ModuleSpec("naver_cafe_intel", ("handle",), naver_cafe_intel, "account", weight=1),
        ModuleSpec("cyworld_intel", ("handle",), cyworld_intel, "account", weight=1),
        ModuleSpec("twitter_jp_intel", ("handle",), twitter_jp_intel, "account", weight=2),
        ModuleSpec("mixi_intel", ("handle",), mixi_intel, "account", weight=1),
        # --- russian_platforms_intel.py: 15 Russian/Eastern European platform arms ---
        ModuleSpec("vk_deep_intel", ("handle",), vk_deep_intel, "account", weight=2),
        ModuleSpec("ok_ru_deep_intel", ("handle",), ok_ru_deep_intel, "account", weight=1),
        ModuleSpec("telegram_public_intel", ("handle",), telegram_public_intel, "account", weight=2),
        ModuleSpec("yandex_map_intel", ("handle",), yandex_map_intel, "account", weight=1),
        ModuleSpec("habr_intel", ("handle",), habr_intel, "account", weight=2),
        ModuleSpec("pikabu_intel", ("handle",), pikabu_intel, "account", weight=1),
        ModuleSpec("livejournal_intel", ("handle",), livejournal_intel, "account", weight=1),
        ModuleSpec("myspace_russia_intel", ("handle",), myspace_russia_intel, "account", weight=1),
        ModuleSpec("mail_ru_intel", ("handle",), mail_ru_intel, "account", weight=1),
        ModuleSpec("zveronline_intel", ("handle",), zveronline_intel, "account", weight=1),
        ModuleSpec("avito_intel", ("handle",), avito_intel, "account", weight=1),
        ModuleSpec("cian_intel", ("handle",), cian_intel, "identity", weight=1),
        ModuleSpec("hh_ru_intel", ("handle",), hh_ru_intel, "identity", weight=2),
        ModuleSpec("superjob_intel", ("handle",), superjob_intel, "identity", weight=1),
        ModuleSpec("linkedin_russia_intel", ("handle",), linkedin_russia_intel, "identity", weight=2),
        # --- food_beverage_intel.py: 15 food/beverage arms ---
        ModuleSpec("yelp_profile_intel", ("handle",), yelp_profile_intel, "account", weight=1),
        ModuleSpec("zomato_intel", ("handle",), zomato_intel, "account", weight=1),
        ModuleSpec("opentable_intel", ("handle",), opentable_intel, "account", weight=1),
        ModuleSpec("allrecipes_intel", ("handle",), allrecipes_intel, "account", weight=1),
        ModuleSpec("food52_intel", ("handle",), food52_intel, "account", weight=1),
        ModuleSpec("seriouseats_intel", ("handle",), seriouseats_intel, "account", weight=1),
        ModuleSpec("epicurious_intel", ("handle",), epicurious_intel, "account", weight=1),
        ModuleSpec("cookpad_intel", ("handle",), cookpad_intel, "account", weight=1),
        ModuleSpec("tasting_table_intel", ("handle",), tasting_table_intel, "account", weight=1),
        ModuleSpec("untappd_intel", ("handle",), untappd_intel, "account", weight=1),
        ModuleSpec("beeradvocate_intel", ("handle",), beeradvocate_intel, "account", weight=1),
        ModuleSpec("ratebeer_intel", ("handle",), ratebeer_intel, "account", weight=1),
        ModuleSpec("vivino_intel", ("handle",), vivino_intel, "account", weight=1),
        ModuleSpec("delish_intel", ("handle",), delish_intel, "account", weight=1),
        ModuleSpec("kitchn_intel", ("handle",), kitchn_intel, "account", weight=1),
        # --- pet_animal_intel.py: 15 pet/animal/veterinary arms ---
        ModuleSpec("petfinder_intel", ("handle",), petfinder_intel, "account", weight=2),
        ModuleSpec("dogster_intel", ("handle",), dogster_intel, "account", weight=2),
        ModuleSpec("catster_intel", ("handle",), catster_intel, "account", weight=2),
        ModuleSpec("purina_intel", ("handle",), purina_intel, "account", weight=2),
        ModuleSpec("vetstreet_intel", ("handle",), vetstreet_intel, "account", weight=2),
        ModuleSpec("petmd_intel", ("handle",), petmd_intel, "account", weight=2),
        ModuleSpec("iheartcats_intel", ("handle",), iheartcats_intel, "account", weight=2),
        ModuleSpec("iheartdogs_intel", ("handle",), iheartdogs_intel, "account", weight=2),
        ModuleSpec("barkpost_intel", ("handle",), barkpost_intel, "account", weight=2),
        ModuleSpec("rover_intel", ("handle",), rover_intel, "account", weight=2),
        ModuleSpec("wag_intel", ("handle",), wag_intel, "account", weight=2),
        ModuleSpec("birdwatchingdaily_intel", ("handle",), birdwatchingdaily_intel, "account", weight=2),
        ModuleSpec("xeno_canto_intel", ("handle",), xeno_canto_intel, "account", weight=2),
        ModuleSpec("ebird_intel", ("handle",), ebird_intel, "account", weight=2),
        ModuleSpec("inaturalist_deep_intel", ("handle",), inaturalist_deep_intel, "account", weight=1),
        # --- fitness_sport_tracking_intel.py: 15 fitness/sport tracking arms ---
        ModuleSpec("runkeeper_intel", ("handle",), runkeeper_intel, "account", weight=1),
        ModuleSpec("mapmyfitness_intel", ("handle",), mapmyfitness_intel, "account", weight=1),
        ModuleSpec("nike_run_club_intel", ("handle",), nike_run_club_intel, "account", weight=1),
        ModuleSpec("adidas_running_intel", ("handle",), adidas_running_intel, "account", weight=1),
        ModuleSpec("garmin_connect_deep_intel", ("handle",), garmin_connect_deep_intel, "account", weight=1),
        ModuleSpec("polar_flow_intel", ("handle",), polar_flow_intel, "account", weight=1),
        ModuleSpec("wahoo_intel", ("handle",), wahoo_intel, "account", weight=1),
        ModuleSpec("sports_tracker_intel", ("handle",), sports_tracker_intel, "account", weight=1),
        ModuleSpec("endomondo_intel", ("handle",), endomondo_intel, "account", weight=1),
        ModuleSpec("fitbit_deep_intel", ("handle",), fitbit_deep_intel, "account", weight=1),
        ModuleSpec("whoop_intel", ("handle",), whoop_intel, "account", weight=1),
        ModuleSpec("oura_ring_intel", ("handle",), oura_ring_intel, "account", weight=1),
        ModuleSpec("eight_sleep_intel", ("handle",), eight_sleep_intel, "account", weight=1),
        ModuleSpec("noom_intel", ("handle",), noom_intel, "account", weight=1),
        ModuleSpec("myfitnesspal_deep_intel", ("handle",), myfitnesspal_deep_intel, "account", weight=1),
        # sports_celebrity_intel
        ModuleSpec("espn_athlete_intel", ("handle",), espn_athlete_intel, "account", weight=1),
        ModuleSpec("sofascore_intel", ("handle",), sofascore_intel, "account", weight=2),
        ModuleSpec("transfermarkt_intel", ("handle",), transfermarkt_intel, "account", weight=1),
        ModuleSpec("sports_reference_intel", ("handle",), sports_reference_intel, "account", weight=1),
        ModuleSpec("nba_intel", ("handle",), nba_intel, "account", weight=1),
        ModuleSpec("fifa_intel", ("handle",), fifa_intel, "account", weight=1),
        ModuleSpec("chess_com_deep_intel", ("handle",), chess_com_deep_intel, "account", weight=2),
        ModuleSpec("lichess_deep_intel", ("handle",), lichess_deep_intel, "account", weight=2),
        ModuleSpec("faceit_deep_intel", ("handle",), faceit_deep_intel, "account", weight=2),
        ModuleSpec("op_gg_deep_intel", ("handle",), op_gg_deep_intel, "account", weight=1),
        ModuleSpec("trackmania_intel", ("handle",), trackmania_intel, "account", weight=1),
        # --- government_public_intel.py: 15 government/public records arms ---
        ModuleSpec("govinfo_intel", ("handle",), govinfo_intel, "account", weight=1),
        ModuleSpec("opensecrets_intel", ("handle",), opensecrets_intel, "account", weight=1),
        ModuleSpec("fec_intel", ("handle",), fec_intel, "account", weight=1),
        ModuleSpec("congress_intel", ("handle",), congress_intel, "account", weight=1),
        ModuleSpec("whitehouse_intel", ("handle",), whitehouse_intel, "account", weight=1),
        ModuleSpec("govtrack_intel", ("handle",), govtrack_intel, "account", weight=1),
        ModuleSpec("ballot_pedia_intel", ("handle",), ballot_pedia_intel, "account", weight=1),
        ModuleSpec("open_data_intel", ("handle",), open_data_intel, "account", weight=1),
        ModuleSpec("uk_parliament_intel", ("handle",), uk_parliament_intel, "account", weight=1),
        ModuleSpec("eu_parliament_intel", ("handle",), eu_parliament_intel, "account", weight=1),
        ModuleSpec("world_bank_intel", ("handle",), world_bank_intel, "account", weight=1),
        ModuleSpec("transparency_intel", ("handle",), transparency_intel, "account", weight=1),
        ModuleSpec("open_corporates_deep_intel", ("handle",), open_corporates_deep_intel, "account", weight=1),
        ModuleSpec("sanction_list_intel", ("handle",), sanction_list_intel, "breach", weight=2),
        ModuleSpec("integrity_watch_intel", ("handle",), integrity_watch_intel, "account", weight=1),
        # security_research_intel
        # lifestyle_fashion_intel
        ModuleSpec("pinterest_deep_intel", ("handle",), pinterest_deep_intel, "account", weight=1),
        ModuleSpec("tumblr_deep_intel", ("handle",), tumblr_deep_intel, "account", weight=1),
        ModuleSpec("lookbook_deep_intel", ("handle",), lookbook_deep_intel, "account", weight=1),
        ModuleSpec("polyvore_intel", ("handle",), polyvore_intel, "account", weight=1),
        ModuleSpec("depop_deep_intel", ("handle",), depop_deep_intel, "account", weight=1),
        ModuleSpec("poshmark_deep_intel", ("handle",), poshmark_deep_intel, "account", weight=1),
        ModuleSpec("vinted_deep_intel", ("handle",), vinted_deep_intel, "account", weight=1),
        ModuleSpec("sephora_intel", ("handle",), sephora_intel, "account", weight=1),
        ModuleSpec("ulta_intel", ("handle",), ulta_intel, "account", weight=1),
        ModuleSpec("beautylish_intel", ("handle",), beautylish_intel, "account", weight=1),
        ModuleSpec("stylewe_intel", ("handle",), stylewe_intel, "account", weight=1),
        ModuleSpec("fashionbeans_intel", ("handle",), fashionbeans_intel, "account", weight=1),
        ModuleSpec("coveteur_intel", ("handle",), coveteur_intel, "account", weight=1),
        ModuleSpec("hypebeast_intel", ("handle",), hypebeast_intel, "account", weight=1),
        ModuleSpec("stockx_intel", ("handle",), stockx_intel, "account", weight=1),
        # gaming_hardware_intel
        ModuleSpec("razer_intel", ("handle",), razer_intel, "account", weight=1),
        ModuleSpec("logitech_intel", ("handle",), logitech_intel, "account", weight=1),
        ModuleSpec("corsair_intel", ("handle",), corsair_intel, "account", weight=1),
        ModuleSpec("asus_rog_intel", ("handle",), asus_rog_intel, "account", weight=1),
        ModuleSpec("nvidia_intel", ("handle",), nvidia_intel, "account", weight=1),
        ModuleSpec("amd_intel", ("handle",), amd_intel, "account", weight=1),
        ModuleSpec("steelseries_intel", ("handle",), steelseries_intel, "account", weight=1),
        ModuleSpec("pcmasterrace_intel", ("handle",), pcmasterrace_intel, "account", weight=1),
        ModuleSpec("twitch_intel", ("handle",), twitch_intel, "account", weight=1),
        ModuleSpec("discord_lookup_intel", ("handle",), discord_lookup_intel, "account", weight=1),
        ModuleSpec("xbox_live_intel", ("handle",), xbox_live_intel, "account", weight=1),
        ModuleSpec("psn_intel", ("handle",), psn_intel, "account", weight=1),
        ModuleSpec("nintendo_intel", ("handle",), nintendo_intel, "account", weight=1),
        ModuleSpec("gog_intel", ("handle",), gog_intel, "account", weight=1),
        ModuleSpec("hackerone_intel", ("handle",), hackerone_intel, "account", weight=2),
        ModuleSpec("bugcrowd_intel", ("handle",), bugcrowd_intel, "account", weight=1),
        ModuleSpec("intigriti_intel", ("handle",), intigriti_intel, "account", weight=1),
        ModuleSpec("ctftime_intel", ("handle",), ctftime_intel, "account", weight=2),
        ModuleSpec("vulnhub_intel", ("handle",), vulnhub_intel, "account", weight=1),
        ModuleSpec("exploit_db_intel", ("handle",), exploit_db_intel, "account", weight=2),
        ModuleSpec("shodan_intel", ("handle",), shodan_intel, "account", weight=1),
        ModuleSpec("virustotal_intel", ("handle",), virustotal_intel, "account", weight=1),
        ModuleSpec("snyk_intel", ("handle",), snyk_intel, "account", weight=1),
        ModuleSpec("securitytrails_intel", ("handle",), securitytrails_intel, "account", weight=1),
        ModuleSpec("pwnedlabs_intel", ("handle",), pwnedlabs_intel, "account", weight=1),
        ModuleSpec("tryhackme_intel", ("handle",), tryhackme_intel, "account", weight=2),
        ModuleSpec("hackthebox_intel", ("handle",), hackthebox_intel, "account", weight=1),
        ModuleSpec("root_me_intel", ("handle",), root_me_intel, "account", weight=1),
        ModuleSpec("pwn_college_intel", ("handle",), pwn_college_intel, "account", weight=1),
        # --- genealogy_ancestry_intel.py: 15 genealogy/ancestry arms ---
        ModuleSpec("ancestry_intel", ("handle", "name"), ancestry_intel, "account", weight=1),
        ModuleSpec("findagrave_intel", ("handle", "name"), findagrave_intel, "account", weight=1),
        ModuleSpec("familysearch_intel", ("handle", "name"), familysearch_intel, "account", weight=1),
        ModuleSpec("geni_intel", ("handle", "name"), geni_intel, "account", weight=1),
        ModuleSpec("wikitree_intel", ("handle", "name"), wikitree_intel, "account", weight=1),
        ModuleSpec("myheritage_intel", ("handle", "name"), myheritage_intel, "account", weight=1),
        ModuleSpec("werelate_intel", ("handle", "name"), werelate_intel, "account", weight=1),
        ModuleSpec("fold3_intel", ("handle", "name"), fold3_intel, "account", weight=1),
        ModuleSpec("newspapers_com_intel", ("handle", "name"), newspapers_com_intel, "account", weight=1),
        ModuleSpec("archives_gov_intel", ("handle", "name"), archives_gov_intel, "account", weight=1),
        ModuleSpec("chronicling_america_intel", ("handle", "name"), chronicling_america_intel, "account", weight=1),
        ModuleSpec("gramps_intel", ("handle", "name"), gramps_intel, "account", weight=1),
        ModuleSpec("irishgenealogy_intel", ("handle", "name"), irishgenealogy_intel, "account", weight=1),
        ModuleSpec("geneanet_intel", ("handle", "name"), geneanet_intel, "account", weight=1),
        ModuleSpec("rootsweb_intel", ("handle", "name"), rootsweb_intel, "account", weight=1),
        # --- dating_niche_intel.py: 15 dating/social/niche platform arms ---
        ModuleSpec("tinder_intel", ("handle",), tinder_intel, "account", weight=2),
        ModuleSpec("hinge_intel", ("handle",), hinge_intel, "account", weight=2),
        ModuleSpec("bumble_deep_intel", ("handle",), bumble_deep_intel, "account", weight=2),
        ModuleSpec("okcupid_intel", ("handle",), okcupid_intel, "account", weight=2),
        ModuleSpec("plenty_of_fish_intel", ("handle",), plenty_of_fish_intel, "account", weight=2),
        ModuleSpec("grindr_intel", ("handle",), grindr_intel, "account", weight=2),
        ModuleSpec("scruff_intel", ("handle",), scruff_intel, "account", weight=2),
        ModuleSpec("her_app_intel", ("handle",), her_app_intel, "account", weight=2),
        ModuleSpec("badoo_intel", ("handle",), badoo_intel, "account", weight=2),
        ModuleSpec("meetic_intel", ("handle",), meetic_intel, "account", weight=2),
        ModuleSpec("match_intel", ("handle",), match_intel, "account", weight=2),
        ModuleSpec("zoosk_intel", ("handle",), zoosk_intel, "account", weight=2),
        ModuleSpec("coffee_meets_bagel_intel", ("handle",), coffee_meets_bagel_niche_intel, "account", weight=2),
        ModuleSpec("eharmony_intel", ("handle",), eharmony_intel, "account", weight=2),
        ModuleSpec("lovoo_intel", ("handle",), lovoo_intel, "account", weight=2),
        # --- latin_american_intel.py: 15 LATAM/Spanish/Portuguese/global platform arms ---
        ModuleSpec("mercadolibre_intel", ("handle",), mercadolibre_intel, "account", weight=2),
        ModuleSpec("rappi_intel", ("handle",), rappi_intel, "account", weight=1),
        ModuleSpec("cornershop_intel", ("handle",), cornershop_intel, "account", weight=1),
        ModuleSpec("olx_intel", ("handle",), olx_intel, "account", weight=2),
        ModuleSpec("enjoei_intel", ("handle",), enjoei_intel, "account", weight=2),
        ModuleSpec("elo7_intel", ("handle",), elo7_intel, "account", weight=2),
        ModuleSpec("ciao_intel", ("handle",), ciao_intel, "account", weight=1),
        ModuleSpec("taringa_intel", ("handle",), taringa_intel, "account", weight=2),
        ModuleSpec("letras_intel", ("handle",), letras_intel, "account", weight=2),
        ModuleSpec("ifunny_intel", ("handle",), ifunny_intel, "account", weight=2),
        ModuleSpec("amino_intel", ("handle",), amino_intel, "account", weight=2),
        ModuleSpec("wattpad_intel", ("handle",), wattpad_intel, "account", weight=2),
        ModuleSpec("deviantart_intel", ("handle",), deviantart_intel, "account", weight=2),
        ModuleSpec("twitter_latam_intel", ("handle",), twitter_latam_intel, "account", weight=2),
        ModuleSpec("linkedin_latam_intel", ("handle",), linkedin_latam_intel, "account", weight=2),
        # --- environment_sustainability_intel.py: 15 environment/sustainability arms ---
        ModuleSpec("inat_intel", ("handle",), inat_intel, "account", weight=1),
        ModuleSpec("ebirdlist_intel", ("handle",), ebirdlist_intel, "account", weight=1),
        ModuleSpec("alltrails_deep_intel", ("handle",), alltrails_deep_intel, "account", weight=1),
        ModuleSpec("strava_deep_intel", ("handle",), strava_deep_intel, "account", weight=1),
        ModuleSpec("peakbagger_intel", ("handle",), peakbagger_intel, "account", weight=1),
        ModuleSpec("summitpost_intel", ("handle",), summitpost_intel, "account", weight=1),
        ModuleSpec("mountainproject_intel", ("handle",), mountainproject_intel, "account", weight=1),
        ModuleSpec("cragconnect_intel", ("handle",), cragconnect_intel, "account", weight=1),
        ModuleSpec("wildernessconnect_intel", ("handle",), wildernessconnect_intel, "account", weight=1),
        ModuleSpec("globalforestwatch_intel", ("handle",), globalforestwatch_intel, "account", weight=1),
        ModuleSpec("carbonfootprint_intel", ("handle",), carbonfootprint_intel, "account", weight=1),
        ModuleSpec("replanet_intel", ("handle",), replanet_intel, "account", weight=1),
        ModuleSpec("climatecolab_intel", ("handle",), climatecolab_intel, "account", weight=1),
        ModuleSpec("greenpeace_intel", ("handle",), greenpeace_intel, "account", weight=1),
        ModuleSpec("treesforall_intel", ("handle",), treesforall_intel, "account", weight=1),
        # --- academic_publisher_intel.py: 15 academic publisher / research database arms ---
        ModuleSpec("ssrn_intel", ("handle",), ssrn_intel, "account", weight=2),
        ModuleSpec("zenodo_intel", ("handle",), zenodo_intel, "account", weight=2),
        ModuleSpec("figshare_intel", ("handle",), figshare_intel, "account", weight=2),
        ModuleSpec("dryad_intel", ("handle", "name"), dryad_intel, "account", weight=2),
        ModuleSpec("osf_io_intel", ("handle",), osf_io_intel, "account", weight=2),
        ModuleSpec("academia_edu_intel", ("handle", "name"), academia_edu_intel, "account", weight=2),
        ModuleSpec("mendeley_intel", ("handle",), mendeley_intel, "account", weight=2),
        ModuleSpec("zotero_intel", ("handle",), zotero_intel, "account", weight=2),
        ModuleSpec("pubpeer_intel", ("handle", "name"), pubpeer_intel, "account", weight=2),
        ModuleSpec("researchgate_deep_intel", ("handle",), researchgate_deep_intel, "account", weight=2),
        ModuleSpec("loop_frontiers_intel", ("handle",), loop_frontiers_intel, "account", weight=2),
        ModuleSpec("nih_reporter_intel", ("handle", "name"), nih_reporter_intel, "account", weight=2),
        ModuleSpec("springer_intel", ("handle", "name"), springer_intel, "account", weight=2),
        ModuleSpec("wiley_intel", ("handle", "name"), wiley_intel, "account", weight=2),
        ModuleSpec("plos_intel", ("handle", "name"), plos_intel, "account", weight=2),
        # digital_nomad_remote_intel
        ModuleSpec("nomadlist_intel", ("handle",), nomadlist_intel, "account", weight=2),
        ModuleSpec("remote_ok_intel", ("handle",), remote_ok_intel, "account", weight=1),
        ModuleSpec("toptal_deep_intel", ("handle",), toptal_deep_intel, "account", weight=1),
        ModuleSpec("malt_intel", ("handle",), malt_intel, "account", weight=1),
        ModuleSpec("contra_intel", ("handle",), contra_intel, "account", weight=1),
        ModuleSpec("99designs_intel", ("handle",), designs99_intel, "account", weight=1),
        ModuleSpec("codementor_intel", ("handle",), codementor_intel, "account", weight=1),
        ModuleSpec("reedsy_intel", ("handle",), reedsy_intel, "account", weight=1),
        ModuleSpec("twine_intel", ("handle",), twine_intel, "account", weight=1),
        ModuleSpec("bark_intel", ("handle",), bark_intel, "account", weight=1),
        ModuleSpec("taskrabbit_intel", ("handle",), taskrabbit_intel, "account", weight=1),
        ModuleSpec("gigsalad_intel", ("handle",), gigsalad_intel, "account", weight=1),
        ModuleSpec("alignable_intel", ("handle",), alignable_intel, "account", weight=1),
        ModuleSpec("proofhub_intel", ("handle",), proofhub_intel, "account", weight=1),
        ModuleSpec("superpeer_intel", ("handle",), superpeer_intel, "account", weight=1),
        # devops_infrastructure_intel
        ModuleSpec("docker_hub_intel", ("handle",), docker_hub_intel, "account", weight=2),
        ModuleSpec("hashicorp_intel", ("handle",), hashicorp_intel, "account", weight=2),
        ModuleSpec("kubernetes_intel", ("handle",), kubernetes_intel, "account", weight=1),
        ModuleSpec("grafana_intel", ("handle",), grafana_intel, "account", weight=1),
        ModuleSpec("jenkins_intel", ("handle",), jenkins_intel, "account", weight=1),
        ModuleSpec("elastic_intel", ("handle",), elastic_intel, "account", weight=2),
        ModuleSpec("atlassian_intel", ("handle",), atlassian_intel, "account", weight=1),
        ModuleSpec("jfrog_intel", ("handle",), jfrog_intel, "account", weight=1),
        ModuleSpec("cloudflare_community_deep_intel", ("handle",), cloudflare_community_deep_intel, "account", weight=2),
        ModuleSpec("mongo_intel", ("handle",), mongo_intel, "account", weight=2),
        ModuleSpec("redis_intel", ("handle",), redis_intel, "account", weight=1),
        ModuleSpec("cypress_intel", ("handle",), cypress_intel, "account", weight=1),
        ModuleSpec("sentry_intel", ("handle",), sentry_intel, "account", weight=1),
        ModuleSpec("postman_community_intel", ("handle",), postman_community_intel, "account", weight=2),
        # automotive_intel
        ModuleSpec("edmunds_intel", ("handle",), edmunds_intel, "account", weight=1),
        ModuleSpec("cars_com_intel", ("handle",), cars_com_intel, "account", weight=1),
        ModuleSpec("autotrader_intel", ("handle",), autotrader_intel, "account", weight=1),
        ModuleSpec("motorsport_intel", ("handle",), motorsport_intel, "account", weight=2),
        ModuleSpec("f1_fantasy_intel", ("handle",), f1_fantasy_intel, "account", weight=1),
        ModuleSpec("bimmerpost_intel", ("handle",), bimmerpost_intel, "account", weight=1),
        ModuleSpec("ford_forum_intel", ("handle",), ford_forum_intel, "account", weight=2),
        ModuleSpec("miata_net_intel", ("handle",), miata_net_intel, "account", weight=1),
        ModuleSpec("caranddriver_intel", ("handle",), caranddriver_intel, "account", weight=2),
        ModuleSpec("topgear_intel", ("handle",), topgear_intel, "account", weight=2),
        ModuleSpec("jalopnik_intel", ("handle",), jalopnik_intel, "account", weight=2),
        ModuleSpec("hemmings_intel", ("handle",), hemmings_intel, "account", weight=2),
        ModuleSpec("bring_a_trailer_intel", ("handle",), bring_a_trailer_intel, "account", weight=2),
        ModuleSpec("rennlist_intel", ("handle",), rennlist_intel, "account", weight=1),
        # esports_gaming_deep_intel
        ModuleSpec("vlr_gg_intel", ("handle",), vlr_gg_intel, "account", weight=2),
        ModuleSpec("aoe_nexus_intel", ("handle",), aoe_nexus_intel, "account", weight=1),
        ModuleSpec("leagueofgraphs_intel", ("handle",), leagueofgraphs_intel, "account", weight=2),
        ModuleSpec("dotabuff_intel", ("handle",), dotabuff_intel, "account", weight=2),
        ModuleSpec("stratz_intel", ("handle",), stratz_intel, "account", weight=2),
        ModuleSpec("aligulac_intel", ("handle",), aligulac_intel, "account", weight=2),
        ModuleSpec("trackmania_exchange_intel", ("handle",), trackmania_exchange_intel, "account", weight=1),
        ModuleSpec("rocket_league_intel", ("handle",), rocket_league_intel, "account", weight=2),
        ModuleSpec("apex_tracker_intel", ("handle",), apex_tracker_intel, "account", weight=2),
        ModuleSpec("overwatch_intel", ("handle",), overwatch_intel, "account", weight=2),
        ModuleSpec("warzone_intel", ("handle",), warzone_intel, "account", weight=2),
        ModuleSpec("escape_from_tarkov_intel", ("handle",), escape_from_tarkov_intel, "account", weight=1),
        ModuleSpec("minecraft_intel", ("handle",), minecraft_intel, "account", weight=2),
        ModuleSpec("roblox_intel", ("handle",), roblox_intel, "account", weight=2),
        # photography_art_intel
        ModuleSpec("vsco_deep_intel", ("handle",), vsco_deep_intel, "account", weight=2),
        ModuleSpec("unsplash_deep_intel", ("handle",), unsplash_deep_intel, "account", weight=2),
        ModuleSpec("pexels_intel", ("handle",), pexels_intel, "account", weight=2),
        ModuleSpec("pixabay_intel", ("handle",), pixabay_intel, "account", weight=2),
        ModuleSpec("artstation_deep_intel", ("handle",), artstation_deep_intel, "account", weight=2),
        ModuleSpec("behance_deep_intel", ("handle",), behance_deep_intel, "account", weight=2),
        ModuleSpec("society6_intel", ("handle",), society6_intel, "account", weight=2),
        ModuleSpec("redbubble_intel", ("handle",), redbubble_intel, "account", weight=2),
        ModuleSpec("teepublic_intel", ("handle",), teepublic_intel, "account", weight=2),
        ModuleSpec("threadless_intel", ("handle",), threadless_intel, "account", weight=2),
        ModuleSpec("shutterstock_deep_intel", ("handle",), shutterstock_deep_intel, "account", weight=2),
        ModuleSpec("adobe_stock_intel", ("handle",), adobe_stock_intel, "account", weight=2),
        ModuleSpec("canva_intel", ("handle",), canva_intel, "account", weight=2),
        ModuleSpec("envato_intel", ("handle",), envato_intel, "account", weight=2),
        # fintech_analyst_intel
        ModuleSpec("seeking_alpha_intel", ("handle",), seeking_alpha_intel, "account", weight=2),
        ModuleSpec("motley_fool_intel", ("handle",), motley_fool_intel, "account", weight=2),
        ModuleSpec("investopedia_intel", ("handle",), investopedia_intel, "account", weight=2),
        ModuleSpec("tradingview_deep_intel", ("handle",), tradingview_deep_intel, "account", weight=2),
        ModuleSpec("stocktwits_intel", ("handle",), stocktwits_intel, "account", weight=2),
        ModuleSpec("marketwatch_intel", ("handle",), marketwatch_intel, "account", weight=2),
        ModuleSpec("coingecko_deep_intel", ("handle",), coingecko_deep_intel, "account", weight=2),
        ModuleSpec("coinmarketcap_intel", ("handle",), coinmarketcap_intel, "account", weight=2),
        ModuleSpec("messari_intel", ("handle",), messari_intel, "account", weight=2),
        ModuleSpec("morning_star_intel", ("handle",), morning_star_intel, "account", weight=2),
        ModuleSpec("bloomberg_intel", ("handle",), bloomberg_intel, "account", weight=2),
        ModuleSpec("forbes_intel", ("handle",), forbes_intel, "account", weight=2),
        ModuleSpec("yahoo_finance_intel", ("handle",), yahoo_finance_intel, "account", weight=2),
        # tech_media_intel
        ModuleSpec("techcrunch_intel", ("handle",), techcrunch_intel, "account", weight=2),
        ModuleSpec("the_verge_intel", ("handle",), the_verge_intel, "account", weight=2),
        ModuleSpec("wired_intel", ("handle",), wired_intel, "account", weight=2),
        ModuleSpec("ars_technica_intel", ("handle",), ars_technica_intel, "account", weight=2),
        ModuleSpec("engadget_intel", ("handle",), engadget_intel, "account", weight=2),
        ModuleSpec("gizmodo_intel", ("handle",), gizmodo_intel, "account", weight=2),
        ModuleSpec("mit_tech_review_intel", ("handle",), mit_tech_review_intel, "account", weight=2),
        ModuleSpec("zdnet_intel", ("handle",), zdnet_intel, "account", weight=2),
        ModuleSpec("computerworld_intel", ("handle",), computerworld_intel, "account", weight=2),
        ModuleSpec("infoworld_intel", ("handle",), infoworld_intel, "account", weight=2),
        ModuleSpec("ieee_spectrum_intel", ("handle",), ieee_spectrum_intel, "account", weight=2),
        ModuleSpec("science_daily_intel", ("handle",), science_daily_intel, "account", weight=2),
# real_estate_intel
# medical_health_intel
# sports_analytics_intel
# alt_social_intel
# fashion_beauty_intel
# data_science_intel
        ModuleSpec("kaggle_intel", ("handle",), kaggle_intel, "account", weight=1),
        ModuleSpec("paperswithcode_intel", ("handle",), paperswithcode_intel, "account", weight=1),
        ModuleSpec("wandb_intel", ("handle",), wandb_intel, "account", weight=1),
        ModuleSpec("roboflow_intel", ("handle",), roboflow_intel, "account", weight=1),
        ModuleSpec("colab_intel", ("handle",), colab_intel, "account", weight=1),
        ModuleSpec("datahub_intel", ("handle",), datahub_intel, "account", weight=1),
        ModuleSpec("data_world_intel", ("handle",), data_world_intel, "account", weight=1),
        ModuleSpec("mode_analytics_intel", ("handle",), mode_analytics_intel, "account", weight=1),
        ModuleSpec("hex_intel", ("handle",), hex_intel, "account", weight=1),
        ModuleSpec("deepnote_intel", ("handle",), deepnote_intel, "account", weight=1),
        ModuleSpec("observable_intel", ("handle",), observable_intel, "account", weight=1),
        ModuleSpec("neptune_ai_intel", ("handle",), neptune_ai_intel, "account", weight=1),
        ModuleSpec("mlflow_intel", ("handle",), mlflow_intel, "account", weight=1),
        ModuleSpec("towards_data_science_intel", ("handle",), towards_data_science_intel, "account", weight=1),
        ModuleSpec("lookbook_intel", ("handle",), lookbook_intel, "account", weight=2),
        ModuleSpec("chicisimo_intel", ("handle",), chicisimo_intel, "account", weight=2),
        ModuleSpec("fashionista_intel", ("handle",), fashionista_intel, "account", weight=2),
        ModuleSpec("vogue_intel", ("handle",), vogue_intel, "account", weight=2),
        ModuleSpec("harpers_bazaar_intel", ("handle",), harpers_bazaar_intel, "account", weight=2),
        ModuleSpec("elle_intel", ("handle",), elle_intel, "account", weight=2),
        ModuleSpec("refinery29_intel", ("handle",), refinery29_intel, "account", weight=2),
        ModuleSpec("net_a_porter_intel", ("handle",), net_a_porter_intel, "account", weight=2),
        ModuleSpec("hypebeast_intel", ("handle",), hypebeast_intel, "account", weight=2),
        ModuleSpec("hypebae_intel", ("handle",), hypebae_intel, "account", weight=2),
        ModuleSpec("highsnobiety_intel", ("handle",), highsnobiety_intel, "account", weight=2),
        ModuleSpec("complex_intel", ("handle",), complex_intel, "account", weight=2),
        ModuleSpec("depop_intel", ("handle",), depop_intel, "account", weight=2),
        ModuleSpec("poshmark_intel", ("handle",), poshmark_intel, "account", weight=2),
        ModuleSpec("thredup_intel", ("handle",), thredup_intel, "account", weight=2),
        ModuleSpec("signal_intel", ("handle",), signal_intel, "account", weight=1),
        ModuleSpec("matrix_org_intel", ("handle",), matrix_org_intel, "account", weight=1),
        ModuleSpec("element_io_intel", ("handle",), element_io_intel, "account", weight=1),
        ModuleSpec("wire_intel", ("handle",), wire_intel, "account", weight=1),
        ModuleSpec("threema_intel", ("handle",), threema_intel, "account", weight=1),
        ModuleSpec("mewe_intel", ("handle",), mewe_intel, "account", weight=1),
        ModuleSpec("minds_intel", ("handle",), minds_intel, "account", weight=1),
        ModuleSpec("gab_intel", ("handle",), gab_intel, "account", weight=1),
        ModuleSpec("parler_intel", ("handle",), parler_intel, "account", weight=1),
        ModuleSpec("gettr_intel", ("handle",), gettr_intel, "account", weight=1),
        ModuleSpec("truth_social_intel", ("handle",), truth_social_intel, "account", weight=1),
        ModuleSpec("rumble_profile_intel", ("handle",), rumble_profile_intel, "account", weight=1),
        ModuleSpec("clouthub_intel", ("handle",), clouthub_intel, "account", weight=1),
        ModuleSpec("spreely_intel", ("handle",), spreely_intel, "account", weight=1),
        ModuleSpec("franksocial_intel", ("handle",), franksocial_intel, "account", weight=1),
        ModuleSpec("fivethirtyeight_intel", ("handle",), fivethirtyeight_intel, "account", weight=2),
        ModuleSpec("the_athletic_intel", ("handle",), the_athletic_intel, "account", weight=2),
        ModuleSpec("bleacher_report_intel", ("handle",), bleacher_report_intel, "account", weight=2),
        ModuleSpec("sports_reference_intel", ("handle",), sports_reference_intel, "account", weight=2),
        ModuleSpec("basketball_ref_intel", ("handle",), basketball_ref_intel, "account", weight=2),
        ModuleSpec("pro_football_ref_intel", ("handle",), pro_football_ref_intel, "account", weight=2),
        ModuleSpec("baseball_ref_intel", ("handle",), baseball_ref_intel, "account", weight=2),
        ModuleSpec("hockey_ref_intel", ("handle",), hockey_ref_intel, "account", weight=2),
        ModuleSpec("fbref_intel", ("handle",), fbref_intel, "account", weight=2),
        ModuleSpec("understat_intel", ("handle",), understat_intel, "account", weight=2),
        ModuleSpec("sofascore_intel", ("handle",), sofascore_intel, "account", weight=2),
        ModuleSpec("whoscored_intel", ("handle",), whoscored_intel, "account", weight=2),
        ModuleSpec("transfermarkt_intel", ("handle",), transfermarkt_intel, "account", weight=2),
        ModuleSpec("healthgrades_intel", ("handle",), healthgrades_intel, "account", weight=2),
        ModuleSpec("zocdoc_intel", ("handle",), zocdoc_intel, "account", weight=2),
        ModuleSpec("doximity_intel", ("handle",), doximity_intel, "account", weight=2),
        ModuleSpec("ratemds_intel", ("handle",), ratemds_intel, "account", weight=2),
        ModuleSpec("vitals_intel", ("handle",), vitals_intel, "account", weight=2),
        ModuleSpec("webmd_intel", ("handle",), webmd_intel, "account", weight=2),
        ModuleSpec("patients_like_me_intel", ("handle",), patients_like_me_intel, "account", weight=2),
        ModuleSpec("iherb_intel", ("handle",), iherb_intel, "account", weight=2),
        ModuleSpec("examine_intel", ("handle",), examine_intel, "account", weight=2),
        ModuleSpec("practo_intel", ("handle",), practo_intel, "account", weight=2),
        ModuleSpec("medscape_intel", ("handle",), medscape_intel, "account", weight=2),
        ModuleSpec("allnurses_intel", ("handle",), allnurses_intel, "account", weight=2),
        ModuleSpec("pharmacy_intel", ("handle",), pharmacy_intel, "account", weight=2),
        ModuleSpec("zillow_intel", ("handle",), zillow_intel, "account", weight=2),
        ModuleSpec("trulia_intel", ("handle",), trulia_intel, "account", weight=2),
        ModuleSpec("realtor_com_intel", ("handle",), realtor_com_intel, "account", weight=2),
        ModuleSpec("redfin_intel", ("handle",), redfin_intel, "account", weight=2),
        ModuleSpec("apartments_intel", ("handle",), apartments_intel, "account", weight=2),
        ModuleSpec("loopnet_intel", ("handle",), loopnet_intel, "account", weight=2),
        ModuleSpec("costar_intel", ("handle",), costar_intel, "account", weight=2),
        ModuleSpec("biggerpockets_intel", ("handle",), biggerpockets_intel, "account", weight=2),
        ModuleSpec("curbed_intel", ("handle",), curbed_intel, "account", weight=2),
        ModuleSpec("point2homes_intel", ("handle",), point2homes_intel, "account", weight=2),
        ModuleSpec("rightmove_intel", ("handle",), rightmove_intel, "account", weight=2),
        ModuleSpec("zoopla_intel", ("handle",), zoopla_intel, "account", weight=2),
        ModuleSpec("domain_com_au_intel", ("handle",), domain_com_au_intel, "account", weight=2),
        ModuleSpec("new_scientist_intel", ("handle",), new_scientist_intel, "account", weight=2),
        # --- local_business_intel.py: 15 local business directory arms ---
        ModuleSpec("yelp_deep_intel", ("handle",), yelp_deep_intel, "account", weight=1),
        ModuleSpec("google_maps_intel", ("handle",), google_maps_intel, "account", weight=1),
        ModuleSpec("tripadvisor_deep_intel", ("handle",), tripadvisor_deep_intel, "account", weight=1),
        ModuleSpec("angi_intel", ("handle",), angi_intel, "account", weight=1),
        ModuleSpec("homeadvisor_intel", ("handle",), homeadvisor_intel, "account", weight=1),
        ModuleSpec("thumbtack_intel", ("handle",), thumbtack_intel, "account", weight=1),
        ModuleSpec("houzz_deep_intel", ("handle",), houzz_deep_intel, "account", weight=1),
        ModuleSpec("hipages_intel", ("handle",), hipages_intel, "account", weight=1),
        ModuleSpec("bark_deep_intel", ("handle",), bark_deep_intel, "account", weight=1),
        ModuleSpec("checkatrade_intel", ("handle",), checkatrade_intel, "account", weight=1),
        ModuleSpec("rated_people_intel", ("handle",), rated_people_intel, "account", weight=1),
        ModuleSpec("bidvine_intel", ("handle",), bidvine_intel, "account", weight=1),
        ModuleSpec("yellow_pages_intel", ("handle",), yellow_pages_intel, "account", weight=1),
        ModuleSpec("bbb_deep_intel", ("handle",), bbb_deep_intel, "account", weight=1),
        ModuleSpec("manta_intel", ("handle",), manta_intel, "account", weight=1),
        # --- creator_economy_intel.py: 15 bio-link / creator economy arms ---
        ModuleSpec("gumroad_deep_intel", ("handle",), gumroad_deep_intel, "account", weight=2),
        ModuleSpec("stan_store_intel_v2", ("handle",), stan_store_intel_v2, "account", weight=2),
        ModuleSpec("linktree_deep_profile_intel", ("handle",), linktree_deep_profile_intel, "account", weight=2),
        ModuleSpec("beacons_deep_intel", ("handle",), beacons_deep_intel, "account", weight=2),
        ModuleSpec("later_intel", ("handle",), later_intel, "account", weight=1),
        ModuleSpec("lnk_bio_intel", ("handle",), lnk_bio_intel, "account", weight=2),
        ModuleSpec("bio_link_deep_intel", ("handle",), bio_link_deep_intel, "account", weight=2),
        ModuleSpec("tap_bio_intel", ("handle",), tap_bio_intel, "account", weight=1),
        ModuleSpec("milkshake_intel", ("handle",), milkshake_creator_intel, "account", weight=1),
        ModuleSpec("carrd_deep_intel", ("handle",), carrd_deep_intel, "account", weight=2),
        ModuleSpec("about_me_deep_intel", ("handle",), about_me_deep_intel, "account", weight=2),
        ModuleSpec("flavors_intel", ("handle",), flavors_intel, "account", weight=1),
        ModuleSpec("fold_io_intel", ("handle",), fold_io_intel, "account", weight=1),
        ModuleSpec("typedream_intel", ("handle",), typedream_intel, "account", weight=1),
        ModuleSpec("universe_intel", ("handle",), universe_intel, "account", weight=1),
        # spiritual_wellness_intel
        ModuleSpec("insight_timer_deep_intel", ("handle",), insight_timer_deep_intel, "account", weight=1),
        ModuleSpec("headspace_community_intel", ("handle",), headspace_community_intel, "account", weight=1),
        ModuleSpec("calm_intel_deep", ("handle",), calm_intel_deep, "account", weight=1),
        ModuleSpec("mindbodyonline_intel", ("handle",), mindbodyonline_intel, "account", weight=1),
        ModuleSpec("yoga_journal_intel", ("handle",), yoga_journal_intel, "account", weight=1),
        ModuleSpec("gaia_intel", ("handle",), gaia_intel, "account", weight=1),
        ModuleSpec("eckharttv_intel", ("handle",), eckharttv_intel, "account", weight=1),
        ModuleSpec("chopra_intel", ("handle",), chopra_intel, "account", weight=1),
        ModuleSpec("sound_cloud_spiritual", ("handle",), sound_cloud_spiritual, "account", weight=1),
        ModuleSpec("patreon_spiritual", ("handle",), patreon_spiritual, "account", weight=1),
        ModuleSpec("ko_fi_intel", ("handle",), ko_fi_intel, "account", weight=1),
        ModuleSpec("donorbox_intel", ("handle",), donorbox_intel, "account", weight=1),
        ModuleSpec("gofundme_intel", ("handle",), gofundme_intel, "account", weight=1),
        ModuleSpec("open_collective_intel", ("handle",), open_collective_intel, "account", weight=2),
        ModuleSpec("change_org_intel", ("handle",), change_org_intel, "account", weight=1),
        # --- travel_adventure_intel.py: 15 travel/adventure/tourism platform arms ---
        ModuleSpec("iata_intel", ("handle",), iata_intel, "account", weight=1),
        ModuleSpec("couchsurfing_intel", ("handle",), couchsurfing_intel, "account", weight=2),
        ModuleSpec("warmshowers_intel", ("handle",), warmshowers_intel, "account", weight=1),
        ModuleSpec("travelfish_intel", ("handle",), travelfish_intel, "account", weight=1),
        ModuleSpec("lonely_planet_intel", ("handle",), lonely_planet_intel, "account", weight=2),
        ModuleSpec("roughguides_intel", ("handle",), roughguides_intel, "account", weight=1),
        ModuleSpec("matador_intel", ("handle",), matador_intel, "account", weight=2),
        ModuleSpec("travel_blog_intel", ("handle",), travel_blog_intel, "account", weight=1),
        ModuleSpec("globalgrind_travel_intel", ("handle",), globalgrind_travel_intel, "account", weight=1),
        ModuleSpec("thorn_tree_intel", ("handle",), thorn_tree_intel, "account", weight=1),
        ModuleSpec("world_nomads_intel", ("handle",), world_nomads_intel, "account", weight=2),
        ModuleSpec("kayak_intel", ("handle",), kayak_intel, "account", weight=1),
        ModuleSpec("hostelworld_intel", ("handle",), hostelworld_intel, "account", weight=1),
        ModuleSpec("booking_com_intel", ("handle",), booking_com_intel, "account", weight=2),
        ModuleSpec("wikivoyage_intel", ("handle",), wikivoyage_intel, "account", weight=1),
        # --- blockchain_web3_intel.py: 15 blockchain/Web3/crypto/DeFi arms ---
        ModuleSpec("etherscan_intel", ("handle",), etherscan_intel, "account", weight=1),
        ModuleSpec("opensea_intel", ("handle",), opensea_intel, "account", weight=1),
        ModuleSpec("rarible_intel", ("handle",), rarible_intel, "account", weight=1),
        ModuleSpec("foundation_intel", ("handle",), foundation_intel, "account", weight=1),
        ModuleSpec("superrare_intel", ("handle",), superrare_intel, "account", weight=1),
        ModuleSpec("nifty_gateway_intel", ("handle",), nifty_gateway_intel, "account", weight=1),
        ModuleSpec("zora_intel", ("handle",), zora_intel, "account", weight=1),
        ModuleSpec("lens_intel", ("handle",), lens_intel, "account", weight=2),
        ModuleSpec("mirror_xyz_intel", ("handle",), mirror_xyz_intel, "account", weight=1),
        ModuleSpec("paragraph_xyz_intel", ("handle",), paragraph_xyz_intel, "account", weight=1),
        ModuleSpec("gitcoin_intel", ("handle",), gitcoin_intel, "account", weight=1),
        ModuleSpec("dework_intel", ("handle",), dework_intel, "account", weight=1),
        ModuleSpec("coordinape_intel", ("handle",), coordinape_intel, "account", weight=1),
        ModuleSpec("guild_xyz_intel", ("handle",), guild_xyz_intel, "account", weight=1),
        ModuleSpec("snapshot_intel", ("handle",), snapshot_intel, "account", weight=1),
        # --- education_deep_intel.py: 15 education/learning/certification platform arms ---
        ModuleSpec("udemy_intel", ("handle",), udemy_intel, "account", weight=2),
        ModuleSpec("coursera_intel_deep", ("handle",), coursera_intel_deep, "account", weight=2),
        ModuleSpec("edx_intel", ("handle",), edx_intel, "account", weight=1),
        ModuleSpec("pluralsight_intel", ("handle",), pluralsight_intel, "account", weight=2),
        ModuleSpec("skillshare_intel", ("handle",), skillshare_intel, "account", weight=1),
        ModuleSpec("khan_academy_intel", ("handle",), khan_academy_intel, "account", weight=1),
        ModuleSpec("codecademy_intel", ("handle",), codecademy_intel, "account", weight=1),
        ModuleSpec("treehouse_intel", ("handle",), treehouse_intel, "account", weight=1),
        ModuleSpec("freeCodeCamp_intel", ("handle",), freeCodeCamp_intel, "account", weight=2),
        ModuleSpec("sololearn_intel", ("handle",), sololearn_intel, "account", weight=1),
        ModuleSpec("brilliant_intel", ("handle",), brilliant_intel, "account", weight=1),
        ModuleSpec("quizlet_intel", ("handle",), quizlet_intel, "account", weight=1),
        ModuleSpec("open_university_intel", ("handle",), open_university_intel, "account", weight=1),
        ModuleSpec("futurelearn_intel", ("handle",), futurelearn_intel, "account", weight=1),
        ModuleSpec("credly_intel", ("handle",), credly_intel, "account", weight=2),
        # --- podcast_media_intel.py: 15 podcast/video/audio media arms ---
        ModuleSpec("anchor_fm_intel", ("handle",), anchor_fm_intel, "account", weight=1),
        ModuleSpec("buzzsprout_intel", ("handle",), buzzsprout_intel, "account", weight=1),
        ModuleSpec("spreaker_intel", ("handle",), spreaker_intel, "account", weight=1),
        ModuleSpec("transistorfm_intel", ("handle",), transistorfm_intel, "account", weight=1),
        ModuleSpec("castos_intel", ("handle",), castos_intel, "account", weight=1),
        ModuleSpec("captivate_intel", ("handle",), captivate_intel, "account", weight=1),
        ModuleSpec("libsyn_intel", ("handle",), libsyn_intel, "account", weight=1),
        ModuleSpec("podchaser_intel", ("handle",), podchaser_intel, "account", weight=1),
        ModuleSpec("listen_notes_intel", ("handle",), listen_notes_intel, "account", weight=1),
        ModuleSpec("podcast_index_intel", ("handle",), podcast_index_intel, "account", weight=1),
        ModuleSpec("vimeo_deep_intel", ("handle",), vimeo_deep_intel, "account", weight=1),
        ModuleSpec("dailymotion_intel", ("handle",), dailymotion_intel, "account", weight=1),
        ModuleSpec("rumble_intel", ("handle",), rumble_intel, "account", weight=1),
        ModuleSpec("odysee_intel", ("handle",), odysee_intel, "account", weight=1),
        ModuleSpec("bitchute_intel", ("handle",), bitchute_intel, "account", weight=1),
        # --- east_asian_intel.py: 15 Japanese/Korean/Chinese platform arms ---
        ModuleSpec("niconico_intel", ("handle",), niconico_intel, "account", weight=1),
        ModuleSpec("pixiv_intel", ("handle",), pixiv_intel, "account", weight=1),
        ModuleSpec("booth_pm_intel", ("handle",), booth_pm_intel, "account", weight=1),
        ModuleSpec("fantia_intel", ("handle",), fantia_intel, "account", weight=1),
        ModuleSpec("skeb_intel", ("handle",), skeb_intel, "account", weight=1),
        ModuleSpec("marshmallow_qa_intel", ("handle",), marshmallow_qa_intel, "account", weight=1),
        ModuleSpec("naver_intel", ("handle",), naver_intel, "account", weight=1),
        ModuleSpec("kakao_story_intel", ("handle",), kakao_story_intel, "account", weight=1),
        ModuleSpec("weibo_cn_intel", ("handle",), weibo_cn_intel, "account", weight=1),
        ModuleSpec("zhihu_cn_intel", ("handle",), zhihu_cn_intel, "account", weight=1),
        ModuleSpec("bilibili_space_intel", ("handle",), bilibili_space_intel, "account", weight=1),
        ModuleSpec("douyin_user_intel", ("handle",), douyin_user_intel, "account", weight=1),
        ModuleSpec("vtuber_wiki_intel", ("handle",), vtuber_wiki_intel, "account", weight=1),
        ModuleSpec("twitter_ja_intel", ("handle",), twitter_ja_intel, "account", weight=1),
        ModuleSpec("line_at_intel", ("handle",), line_at_intel, "account", weight=1),
        # --- health_fitness_intel.py: 15 health/nutrition/fitness tracking arms ---
        ModuleSpec("myfitnesspal_intel", ("handle",), myfitnesspal_intel, "account", weight=1),
        ModuleSpec("cronometer_intel", ("handle",), cronometer_intel, "account", weight=1),
        ModuleSpec("loseit_intel", ("handle",), loseit_intel, "account", weight=1),
        ModuleSpec("fitbit_intel", ("handle",), fitbit_intel, "account", weight=1),
        ModuleSpec("garmin_connect_intel", ("handle",), garmin_connect_intel, "account", weight=1),
        ModuleSpec("polar_intel", ("handle",), polar_intel, "account", weight=1),
        ModuleSpec("wahoo_intel", ("handle",), wahoo_intel, "account", weight=1),
        ModuleSpec("trainerroad_intel", ("handle",), trainerroad_intel, "account", weight=1),
        ModuleSpec("zwift_intel", ("handle",), zwift_intel, "account", weight=1),
        ModuleSpec("peloton_intel", ("handle",), peloton_intel, "account", weight=1),
        ModuleSpec("crossfit_intel", ("handle",), crossfit_intel, "account", weight=1),
        ModuleSpec("wodify_intel", ("handle",), wodify_intel, "account", weight=1),
        ModuleSpec("runkeeper_intel", ("handle",), runkeeper_intel, "account", weight=1),
        ModuleSpec("mapmyfitness_intel", ("handle",), mapmyfitness_intel, "account", weight=1),
        ModuleSpec("strava_intel_deep", ("handle",), strava_intel_deep, "account", weight=1),
        # --- professional_niche_intel.py: 15 niche professional networking arms ---
# music_dj_intel
# food_cooking_intel
        ModuleSpec("food_com_intel", ("handle",), food_com_intel, "account", weight=2),
        ModuleSpec("bon_appetit_intel", ("handle",), bon_appetit_intel, "account", weight=2),
        ModuleSpec("food_network_intel", ("handle",), food_network_intel, "account", weight=2),
        ModuleSpec("tasty_intel", ("handle",), tasty_intel, "account", weight=2),
        ModuleSpec("yummly_intel", ("handle",), yummly_intel, "account", weight=2),
        ModuleSpec("spoonacular_intel", ("handle",), spoonacular_intel, "account", weight=2),
        ModuleSpec("tripadvisor_food_intel", ("handle",), tripadvisor_food_intel, "account", weight=2),
# home_diy_intel
        ModuleSpec("houzz_intel", ("handle",), houzz_intel, "account", weight=2),
        ModuleSpec("apartment_therapy_intel", ("handle",), apartment_therapy_intel, "account", weight=2),
        ModuleSpec("architectural_digest_intel", ("handle",), architectural_digest_intel, "account", weight=2),
        ModuleSpec("dwell_intel", ("handle",), dwell_intel, "account", weight=2),
        ModuleSpec("design_milk_intel", ("handle",), design_milk_intel, "account", weight=2),
        ModuleSpec("dezeen_intel", ("handle",), dezeen_intel, "account", weight=2),
        ModuleSpec("archdaily_intel", ("handle",), archdaily_intel, "account", weight=2),
        ModuleSpec("freshome_intel", ("handle",), freshome_intel, "account", weight=2),
        ModuleSpec("instructables_intel", ("handle",), instructables_intel, "account", weight=2),
        ModuleSpec("hackaday_intel", ("handle",), hackaday_intel, "account", weight=2),
        ModuleSpec("adafruit_intel", ("handle",), adafruit_intel, "account", weight=2),
        ModuleSpec("thingiverse_intel", ("handle",), thingiverse_intel, "account", weight=2),
        ModuleSpec("printables_intel", ("handle",), printables_intel, "account", weight=2),
        ModuleSpec("cults3d_intel", ("handle",), cults3d_intel, "account", weight=2),
        ModuleSpec("betterhelp_intel", ("handle",), betterhelp_intel, "account", weight=2),
        ModuleSpec("talkspace_intel", ("handle",), talkspace_intel, "account", weight=2),
        ModuleSpec("psychologytoday_intel", ("handle",), psychologytoday_intel, "account", weight=2),
        ModuleSpec("therapist_intel", ("handle",), therapist_intel, "account", weight=2),
        ModuleSpec("goodtherapy_intel", ("handle",), goodtherapy_intel, "account", weight=2),
        ModuleSpec("calm_intel", ("handle",), calm_intel, "account", weight=2),
        ModuleSpec("headspace_intel", ("handle",), headspace_intel, "account", weight=2),
        ModuleSpec("happify_intel", ("handle",), happify_intel, "account", weight=2),
        ModuleSpec("moodfit_intel", ("handle",), moodfit_intel, "account", weight=2),
        ModuleSpec("sanvello_intel", ("handle",), sanvello_intel, "account", weight=2),
        ModuleSpec("youper_intel", ("handle",), youper_intel, "account", weight=2),
        ModuleSpec("woebot_intel", ("handle",), woebot_intel, "account", weight=2),
        ModuleSpec("resilience_intel", ("handle",), resilience_intel, "account", weight=2),
        ModuleSpec("nami_intel", ("handle",), nami_intel, "account", weight=2),
        ModuleSpec("verywellmind_intel", ("handle",), verywellmind_intel, "account", weight=2),
        # --- gig_freelance_intel.py: 15 gig economy / freelance marketplace arms ---
        ModuleSpec("upwork_intel", ("handle",), upwork_intel, "account", weight=2),
        ModuleSpec("fiverr_intel", ("handle",), fiverr_intel, "account", weight=2),
        ModuleSpec("freelancer_intel", ("handle",), freelancer_intel, "account", weight=2),
        ModuleSpec("guru_intel", ("handle",), guru_intel, "account", weight=2),
        ModuleSpec("designs99_intel", ("handle",), designs99_intel, "account", weight=2),
        ModuleSpec("designcrowd_intel", ("handle",), designcrowd_intel, "account", weight=2),
        ModuleSpec("peopleperhour_intel", ("handle",), peopleperhour_intel, "account", weight=2),
        ModuleSpec("envato_intel", ("handle",), envato_intel, "account", weight=2),
        ModuleSpec("creative_market_intel", ("handle",), creative_market_intel, "account", weight=2),
        ModuleSpec("redbubble_intel", ("handle",), redbubble_intel, "account", weight=2),
        ModuleSpec("society6_intel", ("handle",), society6_intel, "account", weight=2),
        ModuleSpec("threadless_intel", ("handle",), threadless_intel, "account", weight=2),
        ModuleSpec("zazzle_intel", ("handle",), zazzle_intel, "account", weight=2),
        ModuleSpec("etsy_intel", ("handle",), etsy_intel, "account", weight=2),
        ModuleSpec("amazon_handmade_intel", ("handle",), amazon_handmade_intel, "account", weight=2),
        ModuleSpec("discogs_deep_intel", ("handle",), discogs_deep_intel, "account", weight=2),
        ModuleSpec("rateyourmusic_intel", ("handle",), rateyourmusic_intel, "account", weight=2),
        ModuleSpec("soundcloud_deep_intel", ("handle",), soundcloud_deep_intel, "account", weight=2),
        ModuleSpec("bandcamp_deep_intel", ("handle",), bandcamp_deep_intel, "account", weight=2),
        ModuleSpec("last_fm_deep_intel", ("handle",), last_fm_deep_intel, "account", weight=2),
        ModuleSpec("mixcloud_intel", ("handle",), mixcloud_intel, "account", weight=2),
        ModuleSpec("audiomack_intel", ("handle",), audiomack_intel, "account", weight=2),
        ModuleSpec("reverbnation_intel", ("handle",), reverbnation_intel, "account", weight=2),
        ModuleSpec("djtechtools_intel", ("handle",), djtechtools_intel, "account", weight=2),
        ModuleSpec("resident_advisor_intel", ("handle",), resident_advisor_intel, "account", weight=2),
        ModuleSpec("traxsource_intel", ("handle",), traxsource_intel, "account", weight=2),
        ModuleSpec("beatport_intel", ("handle",), beatport_intel, "account", weight=2),
        ModuleSpec("splice_intel", ("handle",), splice_intel, "account", weight=2),
        ModuleSpec("landr_intel", ("handle",), landr_intel, "account", weight=2),
        ModuleSpec("soundbetter_intel", ("handle",), soundbetter_intel, "account", weight=2),
        ModuleSpec("xing_intel", ("handle",), xing_intel, "account", weight=1),
        ModuleSpec("viadeo_intel", ("handle",), viadeo_intel, "account", weight=1),
        ModuleSpec("alignable_deep_intel", ("handle",), alignable_deep_intel, "account", weight=1),
        ModuleSpec("bark_deep_intel", ("handle",), bark_deep_intel, "account", weight=1),
        ModuleSpec("experts_exchange_intel", ("handle",), experts_exchange_intel, "account", weight=1),
        ModuleSpec("codeproject_intel", ("handle",), codeproject_intel, "account", weight=1),
        ModuleSpec("dzone_intel", ("handle",), dzone_intel, "account", weight=1),
        ModuleSpec("infoq_intel", ("handle",), infoq_intel, "account", weight=1),
        ModuleSpec("techrepublic_intel", ("handle",), techrepublic_intel, "account", weight=1),
        ModuleSpec("smashing_magazine_intel", ("handle",), smashing_magazine_intel, "account", weight=1),
        ModuleSpec("css_tricks_intel", ("handle",), css_tricks_intel, "account", weight=1),
        ModuleSpec("uxdesign_intel", ("handle",), uxdesign_intel, "account", weight=1),
        ModuleSpec("product_hunt_deep_intel", ("handle",), product_hunt_deep_intel, "account", weight=1),
        ModuleSpec("indie_hackers_intel", ("handle",), indie_hackers_intel, "account", weight=1),
        ModuleSpec("betalist_intel", ("handle",), betalist_intel, "account", weight=1),
        # --- book_author_intel.py: 13 book/author/fiction platform arms ---
        ModuleSpec("goodreads_deep_intel", ("handle",), goodreads_deep_intel, "account", weight=2),
        ModuleSpec("librarything_intel", ("handle",), librarything_intel, "account", weight=2),
        ModuleSpec("leafmarks_intel", ("handle",), leafmarks_intel, "account", weight=1),
        ModuleSpec("wattpad_deep_intel", ("handle",), wattpad_deep_intel, "account", weight=2),
        ModuleSpec("royal_road_intel", ("handle",), royal_road_intel, "account", weight=1),
        ModuleSpec("fanfiction_net_intel", ("handle",), fanfiction_net_intel, "account", weight=1),
        ModuleSpec("archiveofourown_intel", ("handle",), archiveofourown_intel, "account", weight=2),
        ModuleSpec("inkitt_intel", ("handle",), inkitt_intel, "account", weight=1),
        ModuleSpec("tapas_intel", ("handle",), tapas_intel, "account", weight=1),
        ModuleSpec("webtoons_intel", ("handle",), webtoons_intel, "account", weight=1),
        ModuleSpec("amazon_author_intel", ("handle",), amazon_author_intel, "account", weight=2),
        ModuleSpec("smashwords_intel", ("handle",), smashwords_intel, "account", weight=1),
        ModuleSpec("draft2digital_intel", ("handle",), draft2digital_intel, "account", weight=1),
        # --- legal_professional_intel.py: 15 legal/court/professional licensing arms ---
        ModuleSpec("avvo_intel", ("handle",), avvo_intel, "account", weight=2),
        ModuleSpec("martindale_intel", ("handle",), martindale_intel, "account", weight=2),
        ModuleSpec("findlaw_intel", ("handle",), findlaw_intel, "account", weight=2),
        ModuleSpec("justia_intel", ("handle",), justia_intel, "account", weight=2),
        ModuleSpec("law_com_intel", ("handle",), law_com_intel, "account", weight=2),
        ModuleSpec("above_law_intel", ("handle",), above_law_intel, "account", weight=2),
        ModuleSpec("lexology_intel", ("handle",), lexology_intel, "account", weight=2),
        ModuleSpec("courtlistener_intel", ("handle",), courtlistener_intel, "account", weight=2),
        ModuleSpec("recap_intel", ("handle",), recap_intel, "account", weight=2),
        ModuleSpec("casetext_intel", ("handle",), casetext_intel, "account", weight=2),
        ModuleSpec("patent_full_intel", ("handle",), patent_full_intel, "account", weight=2),
        ModuleSpec("trademark_intel", ("handle",), trademark_intel, "account", weight=2),
        ModuleSpec("open_secrets_pac_intel", ("handle",), open_secrets_pac_intel, "account", weight=2),
        ModuleSpec("npi_intel", ("handle",), npi_intel, "account", weight=2),
        ModuleSpec("license_intel", ("handle",), license_intel, "account", weight=2),
        # --- nonprofit_activism_intel.py: 15 nonprofit/activism/charity arms ---
        ModuleSpec("idealist_intel", ("handle",), idealist_intel, "account", weight=1),
        ModuleSpec("volunteermatch_intel", ("handle",), volunteermatch_intel, "account", weight=1),
        ModuleSpec("globalgiving_intel", ("handle",), globalgiving_intel, "account", weight=1),
        ModuleSpec("crowdrise_intel", ("handle",), crowdrise_intel, "account", weight=1),
        ModuleSpec("justgiving_intel", ("handle",), justgiving_intel, "account", weight=1),
        ModuleSpec("virgin_money_giving_intel", ("handle",), virgin_money_giving_intel, "account", weight=1),
        ModuleSpec("razoo_intel", ("handle",), razoo_intel, "account", weight=1),
        ModuleSpec("rally_intel", ("handle",), rally_intel, "account", weight=1),
        ModuleSpec("causes_intel", ("handle",), causes_intel, "account", weight=1),
        ModuleSpec("actblue_intel", ("handle",), actblue_intel, "account", weight=1),
        ModuleSpec("fundly_intel", ("handle",), fundly_intel, "account", weight=1),
        ModuleSpec("mightycause_intel", ("handle",), mightycause_intel, "account", weight=1),
        ModuleSpec("charity_navigator_intel", ("handle",), charity_navigator_intel, "account", weight=1),
        ModuleSpec("guidestar_intel", ("handle",), guidestar_intel, "account", weight=1),
        ModuleSpec("causeiq_intel", ("handle",), causeiq_intel, "account", weight=1),
        # --- outdoor_adventure_intel.py: 15 outdoor/climbing/hiking/skiing arms ---
        ModuleSpec("mountain_project_intel", ("handle",), mountain_project_intel, "account", weight=1),
        ModuleSpec("theCrag_intel", ("handle",), theCrag_intel, "account", weight=1),
        ModuleSpec("summit_post_intel", ("handle",), summit_post_intel, "account", weight=1),
        ModuleSpec("peakbagger_deep_intel", ("handle",), peakbagger_deep_intel, "account", weight=1),
        ModuleSpec("hikr_org_intel", ("handle",), hikr_org_intel, "account", weight=1),
        ModuleSpec("gaiagps_intel", ("handle",), gaiagps_intel, "account", weight=1),
        ModuleSpec("outdooractive_intel", ("handle",), outdooractive_intel, "account", weight=1),
        ModuleSpec("trailhead_intel", ("handle",), trailhead_intel, "account", weight=1),
        ModuleSpec("backcountry_intel", ("handle",), backcountry_intel, "account", weight=1),
        ModuleSpec("rei_intel", ("handle",), rei_intel, "account", weight=1),
        ModuleSpec("bivouac_intel", ("handle",), bivouac_intel, "account", weight=1),
        ModuleSpec("snowbrains_intel", ("handle",), snowbrains_intel, "account", weight=1),
        ModuleSpec("powder_intel", ("handle",), powder_intel, "account", weight=1),
        ModuleSpec("surfline_intel", ("handle",), surfline_intel, "account", weight=1),
        ModuleSpec("gripped_intel", ("handle",), gripped_intel, "account", weight=1),
        # --- indian_subcontinent_intel.py: 10 new South Asian platform arms ---
        ModuleSpec("chingari_intel", ("handle",), chingari_intel, "account", weight=2),
        ModuleSpec("roposo_intel", ("handle",), roposo_intel, "account", weight=2),
        ModuleSpec("internshala_intel", ("handle",), internshala_intel, "account", weight=2),
        ModuleSpec("iimjobs_intel", ("handle",), iimjobs_intel, "account", weight=2),
        ModuleSpec("glassdoor_india_intel", ("handle",), glassdoor_india_intel, "account", weight=2),
        ModuleSpec("indiamart_intel", ("handle",), indiamart_intel, "account", weight=2),
        ModuleSpec("quora_india_intel", ("handle",), quora_india_intel, "account", weight=2),
        ModuleSpec("scroll_in_intel", ("handle",), scroll_in_intel, "account", weight=2),
        ModuleSpec("the_wire_intel", ("handle",), the_wire_intel, "account", weight=2),
        ModuleSpec("ndtv_intel", ("handle",), ndtv_intel, "account", weight=2),
        # --- russian_easteurope_intel.py: 15 Russian/Eastern European platform arms ---
        ModuleSpec("vk_intel", ("handle",), vk_intel, "account", weight=2),
        ModuleSpec("ok_ru_deep_intel", ("handle",), ok_ru_deep_intel, "account", weight=2),
        ModuleSpec("mail_ru_intel", ("handle",), mail_ru_intel, "account", weight=2),
        ModuleSpec("yandex_zen_intel", ("handle",), yandex_zen_intel, "account", weight=2),
        ModuleSpec("habr_intel", ("handle",), habr_intel, "account", weight=2),
        ModuleSpec("pikabu_intel", ("handle",), pikabu_intel, "account", weight=2),
        ModuleSpec("dtf_intel", ("handle",), dtf_intel, "account", weight=2),
        ModuleSpec("vc_ru_intel", ("handle",), vc_ru_intel, "account", weight=2),
        ModuleSpec("spark_ru_intel", ("handle",), spark_ru_intel, "account", weight=2),
        ModuleSpec("freelancehunt_intel", ("handle",), freelancehunt_intel, "account", weight=2),
        ModuleSpec("work_ua_intel", ("handle",), work_ua_intel, "account", weight=2),
        ModuleSpec("dou_ua_intel", ("handle",), dou_ua_intel, "account", weight=2),
        ModuleSpec("djinni_intel", ("handle",), djinni_intel, "account", weight=2),
        ModuleSpec("robota_ua_intel", ("handle",), robota_ua_intel, "account", weight=2),
        ModuleSpec("telegram_intel", ("handle",), telegram_intel, "account", weight=2),
        # --- southeast_asian_intel.py: 15 Southeast Asian platform arms ---
        ModuleSpec("tokopedia_intel", ("handle",), tokopedia_intel, "account", weight=2),
        ModuleSpec("bukalapak_intel", ("handle",), bukalapak_intel, "account", weight=2),
        ModuleSpec("shopee_intel", ("handle",), shopee_intel, "account", weight=2),
        ModuleSpec("lazada_intel", ("handle",), lazada_intel, "account", weight=2),
        ModuleSpec("carousell_intel", ("handle",), carousell_intel, "account", weight=2),
        ModuleSpec("kaskus_intel", ("handle",), kaskus_intel, "account", weight=2),
        ModuleSpec("loket_intel", ("handle",), loket_intel, "account", weight=2),
        ModuleSpec("grab_intel", ("handle",), grab_intel, "account", weight=2),
        ModuleSpec("foodpanda_intel", ("handle",), foodpanda_intel, "account", weight=2),
        ModuleSpec("mudah_intel", ("handle",), mudah_intel, "account", weight=2),
        ModuleSpec("iproperty_intel", ("handle",), iproperty_intel, "account", weight=2),
        ModuleSpec("pantip_intel", ("handle",), pantip_intel, "account", weight=2),
        ModuleSpec("wongnai_intel", ("handle",), wongnai_intel, "account", weight=2),
        ModuleSpec("tiki_vn_intel", ("handle",), tiki_vn_intel, "account", weight=2),
        ModuleSpec("sendo_intel", ("handle",), sendo_intel, "account", weight=2),
        # --- african_middleeast_intel.py: 12 new African/Middle Eastern platform arms ---
        ModuleSpec("ok_ru_intel", ("handle",), ok_ru_intel, "account", weight=2),
        ModuleSpec("nairaland_intel", ("handle",), nairaland_intel, "account", weight=2),
        ModuleSpec("jiji_intel", ("handle",), jiji_intel, "account", weight=2),
        ModuleSpec("jumia_intel", ("handle",), jumia_intel, "account", weight=2),
        ModuleSpec("konga_intel", ("handle",), konga_intel, "account", weight=2),
        ModuleSpec("olx_nigeria_intel", ("handle",), olx_nigeria_intel, "account", weight=2),
        ModuleSpec("bayt_intel", ("handle",), bayt_intel, "account", weight=2),
        ModuleSpec("naukrigulf_intel", ("handle",), naukrigulf_intel, "account", weight=2),
        ModuleSpec("wuzzuf_intel", ("handle",), wuzzuf_intel, "account", weight=2),
        ModuleSpec("waseet_intel", ("handle",), waseet_intel, "account", weight=2),
        ModuleSpec("dubizzle_intel", ("handle",), dubizzle_intel, "account", weight=2),
        ModuleSpec("souq_intel", ("handle",), souq_intel, "account", weight=2),
        # --- productivity_tools_intel.py: 15 productivity/SaaS platform arms ---
        ModuleSpec("notion_intel", ("handle",), notion_intel, "account", weight=2),
        ModuleSpec("airtable_intel", ("handle",), airtable_intel, "account", weight=2),
        ModuleSpec("monday_intel", ("handle",), monday_intel, "account", weight=2),
        ModuleSpec("asana_intel", ("handle",), asana_intel, "account", weight=2),
        ModuleSpec("basecamp_intel", ("handle",), basecamp_intel, "account", weight=2),
        ModuleSpec("trello_intel", ("handle",), trello_intel, "account", weight=2),
        ModuleSpec("zapier_intel", ("handle",), zapier_intel, "account", weight=2),
        ModuleSpec("hubspot_intel", ("handle",), hubspot_intel, "account", weight=2),
        ModuleSpec("salesforce_intel", ("handle",), salesforce_intel, "account", weight=2),
        ModuleSpec("zendesk_intel", ("handle",), zendesk_intel, "account", weight=2),
        ModuleSpec("freshdesk_intel", ("handle",), freshdesk_intel, "account", weight=2),
        ModuleSpec("intercom_intel", ("handle",), intercom_intel, "account", weight=2),
        ModuleSpec("clickup_intel", ("handle",), clickup_intel, "account", weight=2),
        ModuleSpec("typeform_intel", ("handle",), typeform_intel, "account", weight=2),
        ModuleSpec("pipedrive_intel", ("handle",), pipedrive_intel, "account", weight=2),
        # --- film_entertainment_intel.py: 15 film/TV/anime/entertainment arms ---
        ModuleSpec("imdb_intel", ("handle",), imdb_intel, "account", weight=2),
        ModuleSpec("letterboxd_intel", ("handle",), letterboxd_intel, "account", weight=2),
        ModuleSpec("icheckmovies_intel", ("handle",), icheckmovies_intel, "account", weight=1),
        ModuleSpec("filmaffinity_intel", ("handle",), filmaffinity_intel, "account", weight=1),
        ModuleSpec("trakt_tv_intel", ("handle",), trakt_tv_intel, "account", weight=2),
        ModuleSpec("simkl_intel", ("handle",), simkl_intel, "account", weight=1),
        ModuleSpec("animeplanet_intel", ("handle",), animeplanet_intel, "account", weight=1),
        ModuleSpec("myanimelist_intel", ("handle",), myanimelist_intel, "account", weight=2),
        ModuleSpec("anilist_intel", ("handle",), anilist_intel, "account", weight=2),
        ModuleSpec("anidb_intel", ("handle",), anidb_intel, "account", weight=1),
        ModuleSpec("kitsu_intel", ("handle",), kitsu_intel, "account", weight=1),
        ModuleSpec("criticker_intel", ("handle",), criticker_intel, "account", weight=1),
        ModuleSpec("metacritic_intel", ("handle",), metacritic_intel, "account", weight=1),
        ModuleSpec("rotten_tomatoes_intel", ("handle",), rotten_tomatoes_intel, "account", weight=1),
        ModuleSpec("fandango_intel", ("handle",), fandango_intel, "account", weight=1),
        ModuleSpec("iracingsim_intel", ("handle",), iracingsim_intel, "account", weight=1),
        ModuleSpec("rf2_intel", ("handle",), rf2_intel, "account", weight=1),
        ModuleSpec("assetto_corsa_intel", ("handle",), assetto_corsa_intel, "account", weight=1),
        ModuleSpec("motorsport_games_intel", ("handle",), motorsport_games_intel, "account", weight=1),
        ModuleSpec("dirt_rally_intel", ("handle",), dirt_rally_intel, "account", weight=1),
        ModuleSpec("gran_turismo_intel", ("handle",), gran_turismo_intel, "account", weight=1),
        ModuleSpec("forza_intel", ("handle",), forza_intel, "account", weight=1),
        ModuleSpec("nascar_intel", ("handle",), nascar_intel, "account", weight=1),
        ModuleSpec("indycar_intel", ("handle",), indycar_intel, "account", weight=1),
        ModuleSpec("f1_forum_intel", ("handle",), f1_forum_intel, "account", weight=1),
        ModuleSpec("autosport_intel", ("handle",), autosport_intel, "account", weight=1),
        ModuleSpec("speedhive_intel", ("handle",), speedhive_intel, "account", weight=1),
        ModuleSpec("pitskill_intel", ("handle",), pitskill_intel, "account", weight=1),
        ModuleSpec("simresults_intel", ("handle",), simresults_intel, "account", weight=1),
        ModuleSpec("traxion_intel", ("handle",), traxion_intel, "account", weight=1),
        # --- tabletop_rpg_intel.py: 15 tabletop RPG/board game/miniature wargaming arms ---
        ModuleSpec("bgg_intel", ("handle",), bgg_intel, "account", weight=1),
        ModuleSpec("rpggeek_intel", ("handle",), rpggeek_intel, "account", weight=1),
        ModuleSpec("dnd_beyond_intel", ("handle",), dnd_beyond_intel, "account", weight=1),
        ModuleSpec("roll20_intel", ("handle",), roll20_intel, "account", weight=1),
        ModuleSpec("foundry_intel", ("handle",), foundry_intel, "account", weight=1),
        ModuleSpec("fantasy_grounds_intel", ("handle",), fantasy_grounds_intel, "account", weight=1),
        ModuleSpec("dmsguild_intel", ("handle",), dmsguild_intel, "account", weight=1),
        ModuleSpec("drivethrurpg_intel", ("handle",), drivethrurpg_intel, "account", weight=1),
        ModuleSpec("warhammerworld_intel", ("handle",), warhammerworld_intel, "account", weight=1),
        ModuleSpec("bolter_intel", ("handle",), bolter_intel, "account", weight=1),
        ModuleSpec("dakkadakka_intel", ("handle",), dakkadakka_intel, "account", weight=1),
        ModuleSpec("tga_intel", ("handle",), tga_intel, "account", weight=1),
        ModuleSpec("reddit_rpg_intel", ("handle",), reddit_rpg_intel, "account", weight=1),
        ModuleSpec("critical_role_intel", ("handle",), critical_role_intel, "account", weight=1),
        ModuleSpec("nerdist_intel", ("handle",), nerdist_intel, "account", weight=1),
        # --- video_creator_intel.py: 15 video creator/YouTube/streaming arms ---
        # youtube_deep_intel already registered above from youtube_deep_intel.py
        ModuleSpec("vimeo_creator_intel", ("handle",), vimeo_creator_intel, "account", weight=2),
        ModuleSpec("dailymotion_deep_intel", ("handle",), dailymotion_deep_intel, "account", weight=2),
        ModuleSpec("streamlabs_intel", ("handle",), streamlabs_intel, "account", weight=1),
        ModuleSpec("streamelements_intel", ("handle",), streamelements_intel, "account", weight=1),
        ModuleSpec("clips_intel", ("handle",), clips_intel, "account", weight=2),
        ModuleSpec("medal_intel", ("handle",), medal_intel, "account", weight=1),
        ModuleSpec("outplayed_intel", ("handle",), outplayed_intel, "account", weight=1),
        ModuleSpec("nimo_intel", ("handle",), nimo_intel, "account", weight=1),
        ModuleSpec("bigo_intel", ("handle",), bigo_intel, "account", weight=1),
        ModuleSpec("trovo_intel", ("handle",), trovo_intel, "account", weight=1),
        ModuleSpec("caffeine_intel", ("handle",), caffeine_intel, "account", weight=1),
        ModuleSpec("theta_intel", ("handle",), theta_intel, "account", weight=1),
        ModuleSpec("coil_intel", ("handle",), coil_intel, "account", weight=1),
        ModuleSpec("radiopublic_intel", ("handle",), radiopublic_intel, "account", weight=1),
        # --- photo_sharing_intel.py: 15 photo sharing/photography community arms ---
        ModuleSpec("fivehundredpx_intel", ("handle",), fivehundredpx_intel, "account", weight=1),
        ModuleSpec("flickr_deep_intel", ("handle",), flickr_deep_intel, "account", weight=2),
        ModuleSpec("smugmug_intel", ("handle",), smugmug_intel, "account", weight=1),
        ModuleSpec("zenfolio_intel", ("handle",), zenfolio_intel, "account", weight=1),
        ModuleSpec("photo_net_intel", ("handle",), photo_net_intel, "account", weight=1),
        ModuleSpec("onex_intel", ("handle",), onex_intel, "account", weight=1),
        ModuleSpec("gurushots_intel", ("handle",), gurushots_intel, "account", weight=1),
        ModuleSpec("lomography_intel", ("handle",), lomography_intel, "account", weight=1),
        ModuleSpec("dpreview_intel", ("handle",), dpreview_intel, "account", weight=1),
        ModuleSpec("photographytalk_intel", ("handle",), photographytalk_intel, "account", weight=1),
        ModuleSpec("digitalrev_intel", ("handle",), digitalrev_intel, "account", weight=1),
        ModuleSpec("pixelz_intel", ("handle",), pixelz_intel, "account", weight=1),
        ModuleSpec("gopro_intel", ("handle",), gopro_intel, "account", weight=1),
        ModuleSpec("dji_intel", ("handle",), dji_intel, "account", weight=2),
        ModuleSpec("natgeo_intel", ("handle",), natgeo_intel, "account", weight=1),
        # --- polyglot_language_intel.py: 15 language learning/polyglot community arms ---
        ModuleSpec("italki_intel", ("handle",), italki_intel, "account", weight=2),
        ModuleSpec("tandem_intel", ("handle",), tandem_intel, "account", weight=2),
        ModuleSpec("hellotalk_intel", ("handle",), hellotalk_intel, "account", weight=2),
        ModuleSpec("speaky_intel", ("handle",), speaky_intel, "account", weight=1),
        ModuleSpec("lang8_intel", ("handle",), lang8_intel, "account", weight=1),
        ModuleSpec("lernu_intel", ("handle",), lernu_intel, "account", weight=1),
        ModuleSpec("esperanto_intel", ("handle",), esperanto_intel, "account", weight=1),
        ModuleSpec("clozemaster_intel", ("handle",), clozemaster_intel, "account", weight=2),
        ModuleSpec("anki_intel", ("handle",), anki_intel, "account", weight=2),
        ModuleSpec("memrise_intel", ("handle",), memrise_intel, "account", weight=2),
        ModuleSpec("rosetta_stone_intel", ("handle",), rosetta_stone_intel, "account", weight=1),
        ModuleSpec("babbel_intel", ("handle",), babbel_intel, "account", weight=1),
        ModuleSpec("forvo_intel", ("handle",), forvo_intel, "account", weight=2),
        ModuleSpec("omniglot_intel", ("handle",), omniglot_intel, "account", weight=1),
        ModuleSpec("fluentin3months_intel", ("handle",), fluentin3months_intel, "account", weight=1),
        # --- crypto_social_intel.py: 15 crypto/DeFi/Web3 arms ---
        ModuleSpec("binance_intel", ("handle",), binance_intel, "account", weight=2),
        ModuleSpec("coinbase_intel", ("handle",), coinbase_intel, "account", weight=2),
        ModuleSpec("kraken_intel", ("handle",), kraken_intel, "account", weight=1),
        ModuleSpec("bitfinex_intel", ("handle",), bitfinex_intel, "account", weight=1),
        ModuleSpec("kucoin_intel", ("handle",), kucoin_intel, "account", weight=1),
        ModuleSpec("crypto_twitter_intel", ("handle",), crypto_twitter_intel, "account", weight=2),
        ModuleSpec("debank_intel", ("handle",), debank_intel, "account", weight=2),
        ModuleSpec("zerion_intel", ("handle",), zerion_intel, "account", weight=2),
        ModuleSpec("nansen_intel", ("handle",), nansen_intel, "account", weight=2),
        ModuleSpec("dune_intel", ("handle",), dune_intel, "account", weight=2),
        ModuleSpec("flipside_intel", ("handle",), flipside_intel, "account", weight=1),
        ModuleSpec("crypto_com_intel", ("handle",), crypto_com_intel, "account", weight=2),
        ModuleSpec("huobi_intel", ("handle",), huobi_intel, "account", weight=1),
        ModuleSpec("bybit_intel", ("handle",), bybit_intel, "account", weight=1),
        ModuleSpec("okx_intel", ("handle",), okx_intel, "account", weight=1),
        # --- hr_recruiting_intel.py: 15 HR/recruiting/talent/job platform arms ---
        ModuleSpec("toptal_intel", ("handle",), toptal_intel, "account", weight=2),
        ModuleSpec("indeed_profile_intel", ("handle",), indeed_profile_intel, "account", weight=1),
        ModuleSpec("hired_intel", ("handle",), hired_intel, "account", weight=2),
        ModuleSpec("angel_list_intel", ("handle",), angel_list_intel, "account", weight=2),
        ModuleSpec("dice_intel", ("handle",), dice_intel, "account", weight=1),
        ModuleSpec("monster_intel", ("handle",), monster_intel, "account", weight=1),
        ModuleSpec("ziprecruiter_intel", ("handle",), ziprecruiter_intel, "account", weight=1),
        ModuleSpec("glassdoor_profile_intel", ("handle",), glassdoor_profile_intel, "account", weight=1),
        ModuleSpec("linkedin_recruiter_intel", ("handle",), linkedin_recruiter_intel, "account", weight=2),
        ModuleSpec("behance_work_intel", ("handle",), behance_work_intel, "account", weight=2),
        ModuleSpec("portfolio_box_intel", ("handle",), portfolio_box_intel, "account", weight=1),
        ModuleSpec("coroflot_intel", ("handle",), coroflot_intel, "account", weight=1),
        ModuleSpec("creativepool_intel", ("handle",), creativepool_intel, "account", weight=1),
        ModuleSpec("carbonmade_intel", ("handle",), carbonmade_intel, "account", weight=1),
        ModuleSpec("about_me_intel", ("handle",), about_me_intel, "account", weight=2),
        # --- genealogy_dna_intel.py: 15 genealogy/ancestry/DNA arms ---
        ModuleSpec("ancestry_intel", ("handle",), ancestry_intel, "account", weight=2),
        ModuleSpec("findagrave_intel", ("handle",), findagrave_intel, "account", weight=1),
        ModuleSpec("wikitree_intel", ("handle",), wikitree_intel, "account", weight=1),
        ModuleSpec("familysearch_intel", ("handle",), familysearch_intel, "account", weight=2),
        ModuleSpec("geni_intel", ("handle",), geni_intel, "account", weight=2),
        ModuleSpec("myheritage_intel", ("handle",), myheritage_intel, "account", weight=2),
        ModuleSpec("werelate_intel", ("handle",), werelate_intel, "account", weight=1),
        ModuleSpec("billiongraves_intel", ("handle",), billiongraves_intel, "account", weight=1),
        ModuleSpec("geneanet_intel", ("handle",), geneanet_intel, "account", weight=1),
        ModuleSpec("gramps_intel", ("handle",), gramps_intel, "account", weight=1),
        ModuleSpec("chronicling_intel", ("handle",), chronicling_intel, "account", weight=1),
        ModuleSpec("fold3_intel", ("handle",), fold3_intel, "account", weight=2),
        ModuleSpec("newspapers_intel", ("handle",), newspapers_intel, "account", weight=1),
        ModuleSpec("archives_intel", ("handle",), archives_intel, "account", weight=1),
        ModuleSpec("familyecho_intel", ("handle",), familyecho_intel, "account", weight=1),
    ]


MODULES = _load()
SEED_TYPES = ("email", "handle", "domain", "name", "password", "url", "image", "phone", "ip")
BY_NAME = {m.name: m for m in MODULES}







