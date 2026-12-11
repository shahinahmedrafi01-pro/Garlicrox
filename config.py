"""Garlicrox.to IDs and texts for the custom bot."""

GUILD_ID = 1517568078416838696

ROLES = {
    "owner": 1580553126363013161,
    "co_owner": 1580563905938460863,
    "bot": 1580576642428829826,
    "verified": 1580566307219312750,
    "member": 1580570592963207280,
    "unverified": 1580574481678737528,
    "jailed": 1580574780464042078,
    "blacklisted": 1580575324742221885,
    "editor": 1580570600253034516,
    "minecraft": 1580568153648533608,
    "roblox": 1580570513103786095,
    "gamer": 1580570544863051907,
    "announcement_ping": 1580570537028096191,
    "giveaway_ping": 1580570440189870251,
    "yt_upload_ping": 1580570504182505572,
}

SOFTWARE_ROLES = {
    "After Effects": 1580664693650096249,
    "Premiere Pro": 1580664698913824932,
    "CapCut": 1580664703963635833,
    "Alight Motion": 1580664708988534855,
}
SOFTWARE_MAX = 2

AGE_ROLES = {
    "13 - 17": 1580664714525155408,
    "17 - 22": 1580664720523006074,
    "22 - 25": 1580664725711093810,
    "25+": 1580664731960746125,
}

GENDER_ROLES = {
    "Boy": 1580664737484513281,
    "Girl": 1580664743075782676,
}

CHANNELS = {
    "verify_now": 1580583308499361792,
    "rules": 1580585358284824686,
    "welcome": 1580584616115306506,
    "good_bye": 1580584668330332312,
    "promotion": 1580586729742536765,  # edits channel
    "logs": 1580681424841736294,
    "staff_chat": 1580590501743042685,
}
# setup channel + promo-requests channel IDs are created at deploy and stored in DB config.

PROMO_DAILY_LIMIT = 3

REJECT_REASONS = [
    "Video quality is too low",
    "Does not match our server standard",
    "Not an edit / wrong content type",
    "Already promoted recently",
    "Other (write your own reason)",
]

STICKY_TEXT = (
    "Submit your video link below. Our staff will review it, "
    "and approved edits will be featured in this channel."
)

WELCOME_TEXT = (
    "Welcome to **Garlicrox.to**, {user}! 🎉\n"
    "Please read the rules and verify yourself to unlock the full server."
)

GOODBYE_TEXT = "**{user}** has left Garlicrox.to. 👋"

VERIFY_TEXT = (
    "👋 **Welcome to Garlicrox.to!**\n"
    "Click **Verify Now** below, answer two quick questions, and the full server will open for you."
)

RULES = {
    "chat": "💬 **Chat Rules**\n1. Be respectful to everyone.\n2. No spam, no self-promotion outside the promotion channel.\n3. No NSFW or offensive content.\n4. Keep conversations in the right channels.",
    "voice": "🎙️ **Voice Rules**\n1. No screaming or ear-rape.\n2. No soundboards spam.\n3. Respect others' turn to speak.\n4. Staff can move or mute disruptive users.",
    "staff": "🛡️ **Staff Rules**\n1. Staff decisions are final — appeal in a ticket.\n2. Do not ping staff without a real reason.\n3. Report problems through the ticket system.",
}
