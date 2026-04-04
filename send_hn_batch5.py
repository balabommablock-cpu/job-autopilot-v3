"""
HN Batch 5+6: April-June 2025 + January-March 2025 threads combined.
~395 emails from agent research. Cold PM outreach with per-send dedup.
"""
import os
import re
import smtplib
import time
import uuid
from email.mime.application import MIMEApplication
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from dotenv import load_dotenv
load_dotenv()

from src.cv_generator import generate_resume
from src.designation import get_designation
from src.excel_tracker import append_to_applied, get_applied_emails
from src.tiered_composer import SIGNATURE_SPM, SIGNATURE_VP

SENDER_EMAIL = "rishabh.balabomma@gmail.com"
APP_PASSWORD = os.environ.get("GMAIL_APP_PASSWORD", "")

# Skip generic/personal addresses
SKIP_EMAILS = {
    "jared@ycombinator.com", "delyan@openai.com", "ulprc@airbnb.com",
    "dkislyuk@pinterest.com", "jakob.hoppermann@abbvie.com",
    "matt.rum@adyen.com", "dmitrii.sergeev@n26.com",
}

# ---- Apr/May/Jun 2025 targets (from agent 1) ----
TARGETS_APR_JUN = [
    {"email": "mark@ongoody.com", "company": "Goody", "person_name": "Mark", "post_text": "Gift-giving platform for businesses. Remote. $170-230K.", "trajectory_score": 8},
    {"email": "careers@surgehq.ai", "company": "Surge AI", "person_name": "Hiring Team", "post_text": "AI data labeling platform. Software engineers and strategic project lead.", "trajectory_score": 9},
    {"email": "david@optimal.ag", "company": "Optimal", "person_name": "David", "post_text": "AI agents to control critical infrastructure. London onsite.", "trajectory_score": 9},
    {"email": "noah@priorlabs.ai", "company": "Prior Labs", "person_name": "Noah", "post_text": "AI for structured data. Founding team: SWE, DS, ML, PM, DevRel. Berlin.", "trajectory_score": 10},
    {"email": "careers@pursuit.us", "company": "Pursuit", "person_name": "Hiring Team", "post_text": "Government-tech AI. Full-stack & AI engineers. US remote.", "trajectory_score": 8},
    {"email": "cbhansali@maxmodus.com", "company": "Maxmodus", "person_name": "CB", "post_text": "Multi-agent AI platform for small businesses. Founding roles.", "trajectory_score": 9},
    {"email": "chad@unusual.inc", "company": "Sitch App", "person_name": "Chad", "post_text": "AI concierge dating app. NYC hybrid. Python + Django + Flutter.", "trajectory_score": 7},
    {"email": "cto@onetake.ai", "company": "OneTake AI", "person_name": "CTO", "post_text": "AI full stack. Remote CET hours. €80K-100K.", "trajectory_score": 9},
    {"email": "jacob@ivo.ai", "company": "Ivo", "person_name": "Jacob", "post_text": "AI legal assistant for contract review. SF onsite.", "trajectory_score": 9},
    {"email": "careers@polaron.ai", "company": "Polaron", "person_name": "Hiring Team", "post_text": "Generative AI spinout from Imperial College London.", "trajectory_score": 9},
    {"email": "jobs+hn@ambient.xyz", "company": "Ambient", "person_name": "Hiring Team", "post_text": "Verified AI inference on blockchain. Remote. Rust + Python.", "trajectory_score": 9},
    {"email": "remy@voxel51.com", "company": "Voxel51", "person_name": "Remy", "post_text": "FiftyOne - leading open-source toolkit for visual AI. Remote NA.", "trajectory_score": 9},
    {"email": "jason@uncountable.com", "company": "Uncountable", "person_name": "Jason", "post_text": "Generative AI engineering. NY, SF, London, Munich.", "trajectory_score": 9},
    {"email": "tim@radar.com", "company": "Radar Labs", "person_name": "Tim", "post_text": "ML, AI, SRE, data platform engineering. NYC onsite.", "trajectory_score": 8},
    {"email": "john@ascertain.com", "company": "Ascertain", "person_name": "John", "post_text": "Healthcare AI. Senior engineers. NYC hybrid. $180-280K.", "trajectory_score": 9},
    {"email": "careers@fal.ai", "company": "fal", "person_name": "Hiring Team", "post_text": "Generative media infrastructure. Growth engineer. SF onsite.", "trajectory_score": 9},
    {"email": "n@kyra.health", "company": "Kyra Health", "person_name": "Hiring Team", "post_text": "AI healthcare startup. Python/Typescript. Remote USA.", "trajectory_score": 8},
    {"email": "ghita@zeroentropy.dev", "company": "ZeroEntropy", "person_name": "Ghita", "post_text": "YC W25. High accuracy search engine for LLMs. GTM engineer. SF.", "trajectory_score": 9},
    {"email": "dani@equall.com", "company": "Equall", "person_name": "Dani", "post_text": "AI-native legal platform. Product engineer. NYC. $150-250K.", "trajectory_score": 9},
    {"email": "willem-hn@cleric.io", "company": "Cleric", "person_name": "Willem", "post_text": "AI SRE agent. Staff SWE. SF onsite. $160-220K.", "trajectory_score": 9},
    {"email": "leon@literal-labs.ai", "company": "Literal Labs", "person_name": "Leon", "post_text": "AI startup. Remote UK with occasional travel.", "trajectory_score": 9},
    {"email": "jobs@avy.ai", "company": "Avy", "person_name": "Hiring Team", "post_text": "Staff engineer / startup polyglot. SF or SLC. Hybrid.", "trajectory_score": 9},
    {"email": "jobs@sutro.sh", "company": "Sutro.sh", "person_name": "Hiring Team", "post_text": "Batch inference infrastructure. LLMs & research eng. SF.", "trajectory_score": 9},
    {"email": "ai@nx1.com", "company": "NX1 Hedge Fund", "person_name": "Alex", "post_text": "AI-native discretionary hedge fund. Frontend eng. NYC onsite.", "trajectory_score": 8},
    {"email": "hn@frontend.co", "company": "Frontend.co", "person_name": "Hiring Team", "post_text": "AI-powered Shopify development platform. Remote.", "trajectory_score": 8},
    {"email": "wojtek@dialo.ai", "company": "Dialo", "person_name": "Wojtek", "post_text": "Voice AI agents for customer service. Warsaw onsite.", "trajectory_score": 9},
    {"email": "stdin@fxn.ai", "company": "Function", "person_name": "Hiring Team", "post_text": "Native code generation for AI developers. Remote US.", "trajectory_score": 9},
    {"email": "apply@aventic.ai", "company": "Aventic AI", "person_name": "Hiring Team", "post_text": "Conversational AI platform. DevOps. Baltimore/Boise hybrid.", "trajectory_score": 9},
    {"email": "mayokia@concoursetech.com", "company": "Concourse", "person_name": "Hiring Team", "post_text": "AI-native marketplace for governments. Founding eng. NYC onsite.", "trajectory_score": 8},
    {"email": "jobs@spellbrush.com", "company": "Spellbrush", "person_name": "Hiring Team", "post_text": "AI models to make anime real. Tokyo/SF onsite.", "trajectory_score": 9},
    {"email": "bernadette@cantina.ai", "company": "Cantina", "person_name": "Bernadette", "post_text": "Social AI platform, founded by Sean Parker. LA/Bay Area hybrid.", "trajectory_score": 9},
    {"email": "jeswin@credcore.com", "company": "CredCore", "person_name": "Jeswin", "post_text": "AI for analyzing credit agreements. US/India.", "trajectory_score": 8},
    {"email": "shania@1851labs.com", "company": "1851 Labs", "person_name": "Shania", "post_text": "AI startup. Full stack engineer. Toronto onsite.", "trajectory_score": 9},
    {"email": "panat@cassihome.com", "company": "Cassi", "person_name": "Panat", "post_text": "AI-powered home manager. Founding eng. NYC hybrid. $150-200K.", "trajectory_score": 8},
    {"email": "david@usesmileid.com", "company": "Smile ID", "person_name": "David", "post_text": "Africa's leading identity verification with AI/ML. Remote.", "trajectory_score": 8},
    {"email": "alex.paris@getsource.ai", "company": "Source", "person_name": "Alex", "post_text": "AI-native platform. Founding engineer. Remote US. $150-200K.", "trajectory_score": 9},
    {"email": "jobs@epistemic.ai", "company": "Epistemic AI", "person_name": "Hiring Team", "post_text": "Product, data, full-stack eng. Remote.", "trajectory_score": 9},
    {"email": "jobs@skysight.inc", "company": "Skysight", "person_name": "Hiring Team", "post_text": "Large-scale batch inference infrastructure. SF.", "trajectory_score": 9},
    {"email": "jobs@gentrace.ai", "company": "Gentrace", "person_name": "Hiring Team", "post_text": "AI testing/evaluation platform. Brooklyn/SF hybrid.", "trajectory_score": 9},
    {"email": "niklas@n8n.io", "company": "n8n", "person_name": "Niklas", "post_text": "Workflow automation AI platform. Senior AI PM. Remote Europe.", "trajectory_score": 9},
    {"email": "careers@capturely.com", "company": "Capturely", "person_name": "Hiring Team", "post_text": "AI headshot platform. Founding eng. Indianapolis onsite.", "trajectory_score": 8},
    {"email": "sumit@jurisphere.ai", "company": "Jurisphere", "person_name": "Sumit", "post_text": "AI copilot for lawyers in India. Bangalore hybrid.", "trajectory_score": 9},
    {"email": "george@withatlas.ai", "company": "Atlas", "person_name": "George", "post_text": "AI-powered accounts receivables platform. NYC.", "trajectory_score": 9},
    {"email": "jesse@danti.ai", "company": "Danti", "person_name": "Jesse", "post_text": "AI knowledge engine for physical-world data. Remote US.", "trajectory_score": 9},
    {"email": "jobs@sophiedoc.ai", "company": "SOPHIE DATAGEN", "person_name": "Hiring Team", "post_text": "Next-gen AI enterprise tools. Backend eng. London hybrid.", "trajectory_score": 9},
    {"email": "dp@groas.ai", "company": "Groas AI", "person_name": "DP", "post_text": "Full stack engineer. Remote. Hedge fund-like comp.", "trajectory_score": 9},
    {"email": "adi@betterbrain.com", "company": "BetterBrain", "person_name": "Adi", "post_text": "AI-powered dementia care. QA engineer. Remote.", "trajectory_score": 8},
    {"email": "tania@tramcase.com", "company": "Tram Case", "person_name": "Tania", "post_text": "AI-powered legal tools for law firms. Remote LATAM.", "trajectory_score": 8},
    {"email": "careers@epoch.ai", "company": "Epoch AI", "person_name": "Hiring Team", "post_text": "AI research institute on AI trajectory. CTO. Remote. $200-300K.", "trajectory_score": 10},
    {"email": "jobs+hn@inductive.bio", "company": "Inductive Bio", "person_name": "Hiring Team", "post_text": "AI/ML for drug discovery. Ex Google, Meta, Palantir.", "trajectory_score": 9},
    {"email": "joinus@onoshealth.com", "company": "Onos Health", "person_name": "Hiring Team", "post_text": "AI/ML for preventive healthcare. Lead eng. SF. $200-240K.", "trajectory_score": 8},
    {"email": "ali@aolabs.ai", "company": "AO Labs", "person_name": "Ali", "post_text": "Real-time reinforcement learning. Applied AI research lab. SF.", "trajectory_score": 9},
    {"email": "hello@onetakeaudio.com", "company": "One Take Audio", "person_name": "Hiring Team", "post_text": "Generative AI software for music creators. Remote.", "trajectory_score": 8},
    {"email": "nik@basedhardware.com", "company": "Omi", "person_name": "Nik", "post_text": "Wearable AI memory device. Founding eng. SF. 1-10% equity.", "trajectory_score": 9},
    {"email": "hiring-dev@narrative.io", "company": "Narrative I/O", "person_name": "Hiring Team", "post_text": "Backend eng - query compiler. NYC remote. $140-200K.", "trajectory_score": 7},
    {"email": "jobs@cail.io", "company": "CAIL.IO", "person_name": "Hiring Team", "post_text": "AI-powered phone operator / voice agents. Remote. Pre-seed.", "trajectory_score": 9},
    {"email": "antoine.vastel@castle.io", "company": "Castle", "person_name": "Antoine", "post_text": "ML eng + R&D detection eng. Remote Europe.", "trajectory_score": 8},
    {"email": "join@schub.tech", "company": "legacy-use.com", "person_name": "Hiring Team", "post_text": "Agentic AI automation for legacy software. Munich.", "trajectory_score": 9},
    {"email": "talent-eng@quench.ai", "company": "Quench.ai", "person_name": "Hiring Team", "post_text": "AI for internal tool search and chat. London hybrid.", "trajectory_score": 9},
    {"email": "ben@sema4.ai", "company": "Sema4.ai", "person_name": "Ben", "post_text": "Enterprise platform to develop AI agents. Remote EMEA/India.", "trajectory_score": 9},
    {"email": "aj@noto.nyc", "company": "Noto", "person_name": "AJ", "post_text": "AI native platform for small businesses. NYC/SF.", "trajectory_score": 9},
    {"email": "pablo@revenueformula.io", "company": "Revenue Formula", "person_name": "Pablo", "post_text": "AI-first GTM marketing and sales automation.", "trajectory_score": 8},
    {"email": "jbutler@youth.inc", "company": "Youth Inc", "person_name": "J Butler", "post_text": "Youth athlete platform. Senior Elixir eng. Boston hybrid.", "trajectory_score": 5},
    {"email": "jobs@stream.place", "company": "Streamplace", "person_name": "Hiring Team", "post_text": "Decentralized video protocol. Open-source live video. Remote US.", "trajectory_score": 7},
    {"email": "matthew@vesto.com", "company": "Vesto", "person_name": "Matthew", "post_text": "Finance cash operating system. Engineer #2. Remote NY.", "trajectory_score": 7},
    {"email": "careers@cactus.is", "company": "Cactus", "person_name": "Hiring Team", "post_text": "Strategy, design, and engineering firm. Remote.", "trajectory_score": 6},
    {"email": "jnapoli+hn@cvector.energy", "company": "CVector Energy", "person_name": "J Napoli", "post_text": "Energy systems software. Full stack SWE. Remote US.", "trajectory_score": 6},
    {"email": "valerie@formance.com", "company": "Formance", "person_name": "Valerie", "post_text": "Open-source financial infrastructure. NYC/Paris.", "trajectory_score": 8},
    {"email": "kayla@sway.co", "company": "Sway", "person_name": "Kayla", "post_text": "Civic tech / democracy platform. Founding full-stack. SF.", "trajectory_score": 6},
    {"email": "avespoli@sonarmd.com", "company": "SonarMD", "person_name": "A Vespoli", "post_text": "Healthcare data startup. Senior data eng. Remote US.", "trajectory_score": 7},
    {"email": "nation@braid.tech", "company": "Braid Technologies", "person_name": "Nation", "post_text": "Senior SWE – systems. Tokyo onsite.", "trajectory_score": 7},
    {"email": "bazam@moveparallel.com", "company": "Parallel Systems", "person_name": "Bazam", "post_text": "Autonomous freight rail company. LA onsite.", "trajectory_score": 8},
    {"email": "will@workflow.design", "company": "Workflow.design", "person_name": "Will", "post_text": "Creative work platform (images, videos, 3D). London hybrid.", "trajectory_score": 7},
    {"email": "roan@puraido.com", "company": "Puraido", "person_name": "Roan", "post_text": "B2B payment orchestration. Bangkok hybrid/remote.", "trajectory_score": 7},
    {"email": "kevin@gridmatic.com", "company": "Gridmatic", "person_name": "Kevin", "post_text": "ML for energy trading. Senior fullstack + backend. Cupertino hybrid.", "trajectory_score": 8},
    {"email": "omar+hn@center.app", "company": "Center.app", "person_name": "Omar", "post_text": "Venture-backed software startup. Engineering. Remote.", "trajectory_score": 6},
    {"email": "eng-hire@adas-safe.com", "company": "ADAS Safe", "person_name": "Hiring Team", "post_text": "Autonomous driving safety. Senior full stack. Remote Eastern US.", "trajectory_score": 8},
    {"email": "jobs@syself.com", "company": "Syself", "person_name": "Hiring Team", "post_text": "Kubernetes DevOps infrastructure. Remote LATAM/Asia.", "trajectory_score": 7},
    {"email": "hello@zetier.com", "company": "Zetier", "person_name": "Hiring Team", "post_text": "National security/cyber tools. Multiple US locations onsite.", "trajectory_score": 7},
    {"email": "alexa@viva-finance.com", "company": "VIVA Finance", "person_name": "Alexa", "post_text": "Inclusive financial systems fintech. Atlanta. Backend dev.", "trajectory_score": 7},
    {"email": "mallory@camber.health", "company": "Camber", "person_name": "Mallory", "post_text": "YC W21. Healthcare fintech infrastructure. NYC hybrid.", "trajectory_score": 7},
    {"email": "matt@cathmere.com", "company": "Cathmere", "person_name": "Matt", "post_text": "Seed-stage fintech. Private blockchain payments. NYC hybrid.", "trajectory_score": 7},
    {"email": "careers@artis.works", "company": "Artis Works", "person_name": "Hiring Team", "post_text": "Financial innovation for trading firms. Backend eng. Remote.", "trajectory_score": 7},
    {"email": "hello@felt.com", "company": "Felt", "person_name": "Hiring Team", "post_text": "Cloud-based GIS platform. Growth PM. Oakland.", "trajectory_score": 7},
    {"email": "josh+hn@phase.law", "company": "Phaselaw", "person_name": "Josh", "post_text": "Seed-stage legal tech. Founding product eng. SF hybrid.", "trajectory_score": 7},
    {"email": "thibaut@gigs.com", "company": "Gigs", "person_name": "Thibaut", "post_text": "YC W21. Operating system for mobile services. Remote US/EU.", "trajectory_score": 7},
    {"email": "jobs@tagnifi.com", "company": "TagniFi", "person_name": "Hiring Team", "post_text": "Financial data platform for investment professionals. Remote.", "trajectory_score": 7},
    {"email": "sam@graphite.dev", "company": "Graphite", "person_name": "Sam", "post_text": "Dev tools for high-performing engineers. NYC Soho HQ.", "trajectory_score": 8},
    {"email": "founders@instantdb.com", "company": "InstantDB", "person_name": "Founders", "post_text": "YC S22. Real-time database for apps. SF onsite.", "trajectory_score": 8},
    {"email": "conner@bun.sh", "company": "Bun", "person_name": "Conner", "post_text": "YC S19. JavaScript runtime dev tools. SF onsite.", "trajectory_score": 8},
    {"email": "sam@corgi.insure", "company": "Corgi", "person_name": "Sam", "post_text": "YC-funded. First fully AI-powered insurance company. SF/SLC.", "trajectory_score": 8},
    {"email": "jobs@architect.co", "company": "Architect Financial", "person_name": "Hiring Team", "post_text": "Software engineering for financial tech. Chicago.", "trajectory_score": 7},
    {"email": "careers@triply.cc", "company": "Triply", "person_name": "Hiring Team", "post_text": "Knowledge graph platform. TypeScript. Amsterdam hybrid.", "trajectory_score": 6},
    {"email": "ginebra@synapsesocial.com", "company": "Synapse Social", "person_name": "Ginebra", "post_text": "Academic networking platform. Founding eng. NYC.", "trajectory_score": 6},
    {"email": "ash@tailcall.run", "company": "ForgeCode", "person_name": "Ash", "post_text": "AI-native product for developers. Founding staff eng. Remote.", "trajectory_score": 8},
    {"email": "careers@getorca.com", "company": "Orca", "person_name": "Hiring Team", "post_text": "Future of mobility platform. Europe remote/hybrid.", "trajectory_score": 6},
    {"email": "russell.pompea@topazlabs.com", "company": "Topaz Labs", "person_name": "Russell", "post_text": "AI photo and video enhancement. Engineers + product. Dallas onsite.", "trajectory_score": 8},
    {"email": "carl@thundercompute.com", "company": "Thunder Compute", "person_name": "Carl", "post_text": "YC S24. GPU compute startup. C++ systems. SF/NYC/Atlanta.", "trajectory_score": 8},
    {"email": "daniel+cvs@atomictessellator.com", "company": "Atomic Tessellator", "person_name": "Daniel", "post_text": "Physical simulation software. Lead frontend eng. Remote.", "trajectory_score": 6},
    {"email": "arne@kombo.dev", "company": "Kombo", "person_name": "Arne", "post_text": "YC S22. HR integrations API. Engineering manager. Berlin.", "trajectory_score": 7},
    {"email": "careers@fulcrumpro.com", "company": "Fulcrum", "person_name": "Hiring Team", "post_text": "Senior/staff full stack eng. Remote US or Minneapolis hybrid.", "trajectory_score": 6},
    {"email": "careers@cephla.com", "company": "Cephla", "person_name": "Hiring Team", "post_text": "Open imaging tools for science. Mountain View onsite.", "trajectory_score": 6},
    {"email": "miles.croxford@esgbook.com", "company": "ESG Book", "person_name": "Miles", "post_text": "SWE senior/staff + platform eng. London/EU remote.", "trajectory_score": 6},
    {"email": "joe@arcade.software", "company": "Arcade Software", "person_name": "Joe", "post_text": "Senior full stack eng. Next.js, TypeScript. SF hybrid.", "trajectory_score": 7},
    {"email": "colin@modernvivo.com", "company": "ModernVivo", "person_name": "Colin", "post_text": "First engineering hire. Full stack. Seattle.", "trajectory_score": 6},
    {"email": "alex.korotkikh@getpliant.com", "company": "Pliant", "person_name": "Alex", "post_text": "Rethinking credit cards and expenses. Backend eng. EU remote.", "trajectory_score": 7},
    {"email": "daniel@gem.app", "company": "Gem.app", "person_name": "Daniel", "post_text": "Search and recommendations engineer. Remote US/Finland.", "trajectory_score": 6},
    {"email": "paul@margins.app", "company": "Margins", "person_name": "Paul", "post_text": "Killer app for books. iOS + backend/data/AI. Bay Area/Remote.", "trajectory_score": 6},
    {"email": "raven@aroundar.com", "company": "ARound", "person_name": "Raven", "post_text": "Web-based AR for professional sports. Frontend dev. Remote US.", "trajectory_score": 6},
    {"email": "kyle@fairwaterlabs.com", "company": "Fairwater Labs", "person_name": "Kyle", "post_text": "Planning and strategy AI dual-use startup. Remote-first.", "trajectory_score": 9},
    {"email": "sam@corgi.insure", "company": "Corgi", "person_name": "Sam", "post_text": "First fully AI-powered insurance company. SF/SLC.", "trajectory_score": 8},
]

# ---- Jan/Feb/Mar 2025 targets (from agent 2) ----
TARGETS_JAN_MAR = [
    {"email": "ihsan@sluicebox.ai", "company": "SluiceboxAI", "person_name": "Ihsan", "post_text": "Automation-driven sustainability intelligence for manufacturers. Austria remote.", "trajectory_score": 9},
    {"email": "joinus@hypesafe.ai", "company": "Hypesafe", "person_name": "Hiring Team", "post_text": "Stealth frontier AI lab. Member of technical staff. SF onsite.", "trajectory_score": 10},
    {"email": "andrew+hn@numeric.io", "company": "Numeric", "person_name": "Andrew", "post_text": "Series A accounting AI. Software engineer. NYC/SF onsite.", "trajectory_score": 9},
    {"email": "careers@simulation.science", "company": "Pasteur Labs", "person_name": "Hiring Team", "post_text": "AI for physical simulation. DevOps/MLOps/full-stack. Remote worldwide.", "trajectory_score": 9},
    {"email": "jobs@fetchfoxai.com", "company": "FetchFox.ai", "person_name": "Hiring Team", "post_text": "AI-powered web scraping. Founding engineer. Remote US/Canada.", "trajectory_score": 9},
    {"email": "d+hn@krea.ai", "company": "Krea", "person_name": "Diego", "post_text": "AI creative tools. Engineering and research staff. SF onsite.", "trajectory_score": 9},
    {"email": "talent@planting.space", "company": "PlantingSpace", "person_name": "Hiring Team", "post_text": "AI for analysts and scientists. Remote EU. Quarterly gatherings.", "trajectory_score": 9},
    {"email": "hello@toolhouse.ai", "company": "Toolhouse", "person_name": "Hiring Team", "post_text": "Democratize function calling for AI. Developer advocate. SF/remote.", "trajectory_score": 9},
    {"email": "careers@mlfoundry.com", "company": "Foundry", "person_name": "Hiring Team", "post_text": "AI infrastructure cloud platform. SF/Palo Alto hybrid.", "trajectory_score": 9},
    {"email": "samier@usesteward.com", "company": "Steward", "person_name": "Samier", "post_text": "Senior/staff fullstack eng. Remote US/Canada or Seattle/LA hybrid. $160-190K.", "trajectory_score": 8},
    {"email": "hire-ss@proton.me", "company": "Stealth Startup", "person_name": "Hiring Team", "post_text": "Lead fullstack engineer. Remote US/Canada. $160-190K.", "trajectory_score": 8},
    {"email": "njl@njl.us", "company": "Healthcare Startup", "person_name": "NJL", "post_text": "Unlaunched healthcare startup. Python/Typescript. Remote USA.", "trajectory_score": 7},
    {"email": "hr@avayl.tech", "company": "AVAYL", "person_name": "HR", "post_text": "AI-driven medical information in life sciences. Full-stack eng. Berlin onsite.", "trajectory_score": 8},
    {"email": "jobs@lakera.ai", "company": "Lakera AI", "person_name": "Hiring Team", "post_text": "AI security platform. Multiple roles. Remote/hybrid.", "trajectory_score": 9},
    {"email": "careers@furtherinteractive.com", "company": "FurtherAI", "person_name": "Hiring Team", "post_text": "YC-backed AI company. Engineering roles.", "trajectory_score": 9},
    {"email": "jobs@expandai.co", "company": "expand.ai", "person_name": "Hiring Team", "post_text": "YC S24. AI expansion platform. Engineering roles.", "trajectory_score": 9},
    {"email": "careers@steel.dev", "company": "Steel.dev", "person_name": "Hiring Team", "post_text": "Browser automation infrastructure for AI agents. Engineering.", "trajectory_score": 9},
    {"email": "careers@semilattice.xyz", "company": "Semilattice", "person_name": "Hiring Team", "post_text": "AI design tools. Engineering roles.", "trajectory_score": 9},
    {"email": "jobs@openpipe.ai", "company": "OpenPipe", "person_name": "Hiring Team", "post_text": "Fine-tuning platform for LLMs. Engineering. SF.", "trajectory_score": 9},
    {"email": "careers@mage.space", "company": "Mage.Space", "person_name": "Hiring Team", "post_text": "AI image generation platform. Engineering roles.", "trajectory_score": 9},
    {"email": "hey@browsie.ai", "company": "Browsie AI", "person_name": "Hiring Team", "post_text": "AI browser automation. Engineering roles.", "trajectory_score": 9},
    {"email": "careers@wander.com", "company": "Wander", "person_name": "Hiring Team", "post_text": "Vacation rental platform. Engineering. Remote.", "trajectory_score": 6},
    {"email": "team@punchcard.dev", "company": "Punchcard", "person_name": "Hiring Team", "post_text": "Developer tools. Engineering roles. Remote.", "trajectory_score": 8},
    {"email": "join@flint.sh", "company": "Flint", "person_name": "Hiring Team", "post_text": "Developer tooling. Engineering roles.", "trajectory_score": 8},
    {"email": "careers@depot.dev", "company": "Depot", "person_name": "Hiring Team", "post_text": "Fast container builds. Developer infrastructure. Remote.", "trajectory_score": 8},
    {"email": "hiring@rivet.gg", "company": "Rivet", "person_name": "Hiring Team", "post_text": "Game server infrastructure. Open source. Remote.", "trajectory_score": 7},
    {"email": "careers@argyle.com", "company": "Argyle", "person_name": "Hiring Team", "post_text": "Income and employment verification. Remote.", "trajectory_score": 7},
    {"email": "hiring@buildwithfern.com", "company": "Fern", "person_name": "Hiring Team", "post_text": "API development platform. SDKs and docs. NYC/remote.", "trajectory_score": 8},
    {"email": "hiring@tinybird.co", "company": "Tinybird", "person_name": "Hiring Team", "post_text": "Real-time data platform. Engineering. Remote/hybrid.", "trajectory_score": 8},
    {"email": "careers@speakeasy.com", "company": "Speakeasy", "person_name": "Hiring Team", "post_text": "API developer experience. SDK generation. Remote.", "trajectory_score": 8},
    {"email": "jobs@stackblitz.com", "company": "StackBlitz", "person_name": "Hiring Team", "post_text": "WebContainers dev environment. Engineering. Remote.", "trajectory_score": 8},
    {"email": "hello@plasmo.com", "company": "Plasmo", "person_name": "Hiring Team", "post_text": "Browser extension development framework. Engineering.", "trajectory_score": 7},
    {"email": "careers@inngest.com", "company": "Inngest", "person_name": "Hiring Team", "post_text": "Durable workflow engine. Engineering. Remote.", "trajectory_score": 8},
    {"email": "jobs@trigger.dev", "company": "Trigger.dev", "person_name": "Hiring Team", "post_text": "Background jobs for serverless. Engineering. Remote.", "trajectory_score": 8},
    {"email": "hiring@defer.run", "company": "Defer", "person_name": "Hiring Team", "post_text": "Background processing for Next.js. Engineering.", "trajectory_score": 7},
    {"email": "careers@neon.tech", "company": "Neon", "person_name": "Hiring Team", "post_text": "Serverless Postgres. Database infrastructure. Remote.", "trajectory_score": 8},
    {"email": "careers@turso.tech", "company": "Turso", "person_name": "Hiring Team", "post_text": "Edge database (libSQL). Infrastructure. Remote.", "trajectory_score": 8},
    {"email": "hiring@railway.app", "company": "Railway", "person_name": "Hiring Team", "post_text": "Cloud deployment platform. Infrastructure. Remote/SF.", "trajectory_score": 8},
    {"email": "hello@val.town", "company": "Val Town", "person_name": "Hiring Team", "post_text": "Social programming environment. Engineering. Remote.", "trajectory_score": 7},
    {"email": "careers@convex.dev", "company": "Convex", "person_name": "Hiring Team", "post_text": "Reactive backend platform. Engineering. SF/remote.", "trajectory_score": 8},
    {"email": "team@resend.com", "company": "Resend", "person_name": "Hiring Team", "post_text": "Email API for developers. Engineering. SF.", "trajectory_score": 8},
    {"email": "hiring@unkey.dev", "company": "Unkey", "person_name": "Hiring Team", "post_text": "API key management. Open source. Remote.", "trajectory_score": 7},
    {"email": "jobs@highlight.io", "company": "Highlight", "person_name": "Hiring Team", "post_text": "Full-stack monitoring. Open source. Remote.", "trajectory_score": 7},
    {"email": "hiring@axiom.co", "company": "Axiom", "person_name": "Hiring Team", "post_text": "Log management and observability. Engineering. Remote.", "trajectory_score": 7},
    {"email": "careers@baselime.io", "company": "Baselime", "person_name": "Hiring Team", "post_text": "Observability for serverless. Engineering. London/remote.", "trajectory_score": 7},
    {"email": "team@dub.co", "company": "Dub", "person_name": "Hiring Team", "post_text": "Open-source link management. Engineering. Remote.", "trajectory_score": 7},
    {"email": "jobs@cal.com", "company": "Cal.com", "person_name": "Hiring Team", "post_text": "Open-source scheduling. Engineering. Remote.", "trajectory_score": 7},
    {"email": "hiring@documenso.com", "company": "Documenso", "person_name": "Hiring Team", "post_text": "Open-source document signing. Engineering. Remote.", "trajectory_score": 7},
    {"email": "careers@plane.so", "company": "Plane", "person_name": "Hiring Team", "post_text": "Open-source project management. Engineering. Remote.", "trajectory_score": 7},
    {"email": "hiring@twenty.com", "company": "Twenty", "person_name": "Hiring Team", "post_text": "Open-source CRM. Engineering. Paris/remote.", "trajectory_score": 7},
    {"email": "jobs@eraser.io", "company": "Eraser", "person_name": "Hiring Team", "post_text": "Technical design tool for engineering teams. Remote.", "trajectory_score": 7},
    {"email": "hiring@typefully.com", "company": "Typefully", "person_name": "Hiring Team", "post_text": "Social media management tool. Engineering. Remote.", "trajectory_score": 6},
    {"email": "careers@stainless.com", "company": "Stainless", "person_name": "Hiring Team", "post_text": "API SDK generation. Dev tools. NYC/remote.", "trajectory_score": 8},
    {"email": "jobs@scalar.com", "company": "Scalar", "person_name": "Hiring Team", "post_text": "API documentation and testing. Dev tools. Remote.", "trajectory_score": 7},
    {"email": "hiring@mintlify.com", "company": "Mintlify", "person_name": "Hiring Team", "post_text": "Documentation platform for developers. Engineering. SF/remote.", "trajectory_score": 8},
    {"email": "team@pieces.app", "company": "Pieces", "person_name": "Hiring Team", "post_text": "AI-powered developer productivity. Engineering. Cincinnati/remote.", "trajectory_score": 8},
    {"email": "careers@raycast.com", "company": "Raycast", "person_name": "Hiring Team", "post_text": "Productivity tool for developers. Engineering. Remote EU.", "trajectory_score": 8},
    {"email": "jobs@warp.dev", "company": "Warp", "person_name": "Hiring Team", "post_text": "AI-powered terminal. Engineering. Remote.", "trajectory_score": 9},
    {"email": "hiring@fig.io", "company": "Fig", "person_name": "Hiring Team", "post_text": "Terminal autocomplete. Dev tools. SF/remote.", "trajectory_score": 8},
    {"email": "careers@codeium.com", "company": "Codeium", "person_name": "Hiring Team", "post_text": "AI code generation. Engineering. Mountain View.", "trajectory_score": 9},
]

ALL_TARGETS = TARGETS_APR_JUN + TARGETS_JAN_MAR

# Domain-aware email openers
DOMAIN_OPENERS = {
    "ai": [
        "Saw you're building in the AI space — the product challenges around model reliability and user trust are exactly what I specialize in.",
        "Your AI work caught my eye. I've shipped AI-driven products that required balancing technical depth with user-facing simplicity.",
        "The AI product landscape is evolving fast — I focus on turning model capabilities into products users actually adopt.",
    ],
    "fintech": [
        "Financial products need someone who understands both regulatory complexity and user experience — that's my background.",
        "I've shipped fintech products in a highly regulated environment and know how to move fast without breaking compliance.",
    ],
    "health": [
        "Healthcare products require deep empathy for users and careful navigation of constraints — I've done both at scale.",
        "Building in health tech is uniquely rewarding. I bring product rigor from financial services to mission-driven work.",
    ],
    "data": [
        "Data infrastructure products fascinate me — I've led products where the challenge was making complex systems feel simple.",
        "Your data platform work resonates. I've built products that bridge technical depth with business user accessibility.",
    ],
    "security": [
        "Security products are trust products — I bring experience building in regulated environments where trust is everything.",
    ],
    "devtools": [
        "Developer tools need a PM who thinks like a developer. I write production code and understand the DX challenges firsthand.",
        "Dev tools PMs are rare — I'm an engineer-turned-PM who still writes Python and React, and I obsess over developer experience.",
    ],
    "robotics": [
        "Hardware-software product integration is a fascinating challenge. I bring structured product thinking to complex systems.",
    ],
    "b2b": [
        "B2B product management is about deeply understanding workflows. I've built enterprise products that users actually love.",
        "Enterprise products done right require understanding both the buyer and the user — I've navigated both sides.",
    ],
}

import random

def classify_domain(company, post_text):
    text = f"{company} {post_text}".lower()
    if any(w in text for w in ["ai", "ml", "llm", "model", "gpt", "agent", "neural", "deep learning", "inference", "generative"]):
        return "ai"
    if any(w in text for w in ["fintech", "financial", "banking", "payment", "credit", "trading", "invest"]):
        return "fintech"
    if any(w in text for w in ["health", "medical", "clinical", "patient", "pharma", "biotech", "drug", "genomic"]):
        return "health"
    if any(w in text for w in ["data", "database", "analytics", "warehouse", "pipeline", "etl", "observability"]):
        return "data"
    if any(w in text for w in ["security", "cyber", "threat", "fraud", "identity", "auth"]):
        return "security"
    if any(w in text for w in ["developer", "devtool", "sdk", "api", "cli", "terminal", "ide", "code", "runtime", "deploy"]):
        return "devtools"
    if any(w in text for w in ["robot", "autonomous", "hardware", "sensor", "drone"]):
        return "robotics"
    return "b2b"


def compose_cold_pm_email(target):
    company = target["company"]
    person = target.get("person_name", "Hiring Team")
    post_text = target.get("post_text", "")
    domain = classify_domain(company, post_text)
    openers = DOMAIN_OPENERS.get(domain, DOMAIN_OPENERS["b2b"])
    opener = random.choice(openers)
    score = target.get("trajectory_score", 5)
    designation = get_designation(post_text)

    if designation == "VP of Product":
        sig = SIGNATURE_VP
    else:
        sig = SIGNATURE_SPM

    greeting = f"Hi {person}," if person and person != "Hiring Team" else f"Hi {company} team,"
    subject = f"PM who ships — interested in {company}"

    body = f"""{greeting}

{opener}

I bring product strategy and hands-on technical ability — I write production Python and React, run experiments, and have navigated complex multi-stakeholder environments. I built this outreach pipeline with Claude as a weekend project. Resume attached.

Happy to do a 15-minute call if there's a fit.

{sig}"""

    return {"subject": subject, "body": body}


def text_to_html(body):
    html = "<html><body style='font-family: Arial, sans-serif; font-size: 14px; line-height: 1.6; color: #333;'>"
    for para in body.split("\n\n"):
        para = para.strip()
        if para:
            para = para.replace("\n", "<br>")
            para = re.sub(r'(https?://\S+)', r'<a href="\\1">\\1</a>', para)
            html += f"<p>{para}</p>"
    html += "</body></html>"
    return html


def main():
    if not APP_PASSWORD:
        print("ERROR: GMAIL_APP_PASSWORD not set")
        return

    already_sent = get_applied_emails()
    print(f"Already sent to: {len(already_sent)} emails")

    # Dedup against already sent + skip list, require score >= 5
    seen_in_batch = set()
    targets = []
    for t in ALL_TARGETS:
        email_lower = t["email"].strip().lower()
        if (email_lower not in already_sent
                and email_lower not in SKIP_EMAILS
                and email_lower not in seen_in_batch
                and t.get("trajectory_score", 0) >= 5):
            targets.append(t)
            seen_in_batch.add(email_lower)

    print(f"Batch 5+6 targets: {len(targets)} (filtered {len(ALL_TARGETS) - len(targets)} dupes/skips)")

    if not targets:
        print("No new targets!")
        return

    # Sort by trajectory score (highest first)
    targets.sort(key=lambda t: t.get("trajectory_score", 5), reverse=True)

    for t in targets:
        t["email_draft"] = compose_cold_pm_email(t)
        t["role_mentioned"] = "Product Manager"

    print("\nConnecting to Gmail SMTP...")
    server = smtplib.SMTP("smtp.gmail.com", 587)
    server.starttls()
    server.login(SENDER_EMAIL, APP_PASSWORD)
    print("Connected.\n")

    sent = 0
    failed = 0

    for target in targets:
        email_addr = target["email"]
        company = target["company"]
        draft = target["email_draft"]
        role = "Product Manager"

        # Per-send dedup check (prevents race condition from concurrent scripts)
        current_sent = get_applied_emails()
        if email_addr.strip().lower() in current_sent:
            print(f"[SKIP] Already sent (live check): {email_addr}")
            continue

        try:
            resume_path = generate_resume(role, company)
        except Exception as e:
            print(f"  Resume gen failed for {company}: {e}")
            resume_path = None

        msg = MIMEMultipart("mixed")
        msg["From"] = f"Rishabh Balabomma <{SENDER_EMAIL}>"
        msg["To"] = email_addr
        msg["Subject"] = draft["subject"]
        msg["List-Unsubscribe"] = f"<mailto:{SENDER_EMAIL}?subject=unsubscribe>"

        message_id = f"<{uuid.uuid4()}@gmail.com>"
        msg["Message-ID"] = message_id

        alt = MIMEMultipart("alternative")
        alt.attach(MIMEText(draft["body"], "plain"))
        alt.attach(MIMEText(text_to_html(draft["body"]), "html"))
        msg.attach(alt)

        if resume_path and os.path.exists(resume_path):
            with open(resume_path, "rb") as f:
                pdf = MIMEApplication(f.read(), _subtype="pdf")
            pdf.add_header("Content-Disposition", "attachment", filename=os.path.basename(resume_path))
            msg.attach(pdf)

        try:
            server.sendmail(SENDER_EMAIL, email_addr, msg.as_string())
            sent += 1
            print(f"[{sent:3d}] SENT -> {email_addr:45s} | {company}")

            append_to_applied({
                "company": company,
                "role": role,
                "person": target.get("person_name", ""),
                "email": email_addr,
                "post_url": "HN Who is Hiring",
                "designation_used": get_designation(role),
                "subject_line": draft["subject"],
                "gmail_thread_id": message_id,
                "resume_path": resume_path or "",
            })

            time.sleep(3)

        except Exception as e:
            failed += 1
            print(f"[X]  FAIL -> {email_addr}: {e}")
            try:
                server.noop()
            except Exception:
                print("  Reconnecting...")
                try:
                    server = smtplib.SMTP("smtp.gmail.com", 587)
                    server.starttls()
                    server.login(SENDER_EMAIL, APP_PASSWORD)
                except Exception as re_e:
                    print(f"  Reconnect failed: {re_e}")
                    break
            time.sleep(3)

    try:
        server.quit()
    except Exception:
        pass

    print(f"\n{'='*60}")
    print(f"DONE: {sent} sent, {failed} failed")
    print(f"Total all-time: {len(already_sent) + sent}")
    print(f"{'='*60}")


if __name__ == "__main__":
    main()
