
import os
import logging
import json
import asyncio
import random
import re
from datetime import datetime
import yt_dlp as youtube_dl
import openai
from telegram import (
    Update,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    ReplyKeyboardMarkup,
    ReplyKeyboardRemove
)
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    ConversationHandler,
    filters,
    CallbackQueryHandler,
    PicklePersistence
)

# -------------------- Basic Configuration --------------------
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO,
    filename='noot_noot_bot.log'
)
logger = logging.getLogger(__name__)

# Bot Token
TOKEN = "6537001426:AAG5DAVehm3BPOxhMbuFEjQ9mE0Q9ClieNw"

# OpenAI API Key
OPENAI_API_KEY = ""

# Conversation states
(
    AI_CHAT_MODE, MUSIC_SEARCH_MODE, STICKER_MODE,
    IMAGE_GEN_MODE, ADMIN_SETTINGS, USER_RECOGNITION,
    CUSTOM_ACTION, MEMORY_MODE
) = range(8)

# Data files
DATA_FILES = {
    'users': 'data/users.json',
    'music_history': 'data/music_history.json',
    'conversations': 'data/conversations.json',
    'sticker_packs': 'data/sticker_packs.json',
    'settings': 'data/settings.json',
    'user_profiles': 'data/user_profiles.json'
}

# Default admins
DEFAULT_ADMINS = ["1438059663", "7604169081", "5549148010"]

# Ensure data directory exists
os.makedirs('data', exist_ok=True)
os.makedirs('downloads', exist_ok=True)
os.makedirs('images', exist_ok=True)

# Initialize OpenAI client
if OPENAI_API_KEY:
    from openai import OpenAI
    openai_client = OpenAI(api_key=OPENAI_API_KEY)
else:
    openai_client = None

# -------------------- Enhanced Iraqi AI System --------------------
class AdvancedIraqiAI:
    def __init__(self):
        self.personalities = {
            "default": {
                "traits": ["مرح", "طريف", "ذكي", "سريع البديهة", "يعرف الكثير عن الثقافة العراقية"],
                "speech_patterns": ["نوط نوط!", "والله!", "يا سيدي!", "ههههه", "بالله عليك!"]
            },
            "yousif": {
                "traits": ["مؤخرته كبيرة", "يتعرض للمزاح كثيرا", "صبور", "طيب القلب"],
                "speech_patterns": ["يا يوسف!", "شكد كبرت المؤخرة!", "ههههه يوسف"]
            },
            "firas": {
                "traits": ["مضحك", "يحب المزاح على يوسف", "ذكي", "سريع البديهة"],
                "speech_patterns": ["والله فكرتني بيوسف!", "ههههه", "يا زلمه!"]
            },
            "mohammed": {
                "traits": ["ضعيف في الكتابة", "يخطئ كثيرا في الكتابة", "طيب", "صبور"],
                "speech_patterns": ["صحح كلامك يا محمد!", "فهمتك مع انك مكتوب غلط!", "ههههه"]
            }
        }

        self.iraqi_slang = {
            "هلو": ["هلوات!", "هلا والله!", "هلوووو!"],
            "شلونك": ["تمام الحمدلله!", "ماشي الحال!", "كويس والله!"],
            "نوط": ["نوط نوط!", "نوووووط!", "نوط نوط نوط!"],
            "يوسف": ["يوسف المؤخرة الكبيرة!", "ههههه يوسف!", "شلونك يا يوسف!"],
            "فراس": ["يا زلمه!", "فراس شلونك!", "ههههه فراس!"],
            "محمد": ["صحح كتابتك يا محمد!", "فهمتك يا محمد!", "ههههه محمد!"]
        }

        self.iraqi_swears = [
            "كلب", "ابن الكلب", "عير", "كحبة", "طيز", "طوبز", "خرا", "زق"
        ]

        self.gaming_terms = {
            "فورتنايت": ["لعبة حلوة!", "والله زينة!", "ههههه تلعب فورتنايت!"],
            "ببجي": ["ببجي زينة!", "والله لعبة حلوة!", "ههههه تلعب ببجي!"],
            "فيفا": ["فيفا زينة!", "والله لعبة حلوة!", "ههههه تلعب فيفا!"],
            "كول اوف ديوتي": ["كول اوف ديوتي زينة!", "والله لعبة حلوة!", "ههههه تلعب كول اوف ديوتي!"]
        }

        self.study_terms = {
            "رياضيات": ["رياضيات زينة!", "والله مادة حلوة!", "ههههه تدرس رياضيات!"],
            "فيزياء": ["فيزياء زينة!", "والله مادة حلوة!", "ههههه تدرس فيزياء!"],
            "كيمياء": ["كيمياء زينة!", "والله مادة حلوة!", "ههههه تدرس كيمياء!"],
            "عربي": ["عربي زينة!", "والله مادة حلوة!", "ههههه تدرس عربي!"]
        }

    async def generate_response(self, user_id, message, context=None):
        """Generate intelligent response using advanced AI"""
        try:
            # Load user profile
            user_profile = self.get_user_profile(user_id)

            # Check for direct commands
            if message.startswith("قول "):
                return message[4:]

            if message.startswith("رد على ") and context:
                parts = message.split(" ")
                if len(parts) >= 3:
                    user_name = parts[2]
                    reply_text = " ".join(parts[3:])
                    return f"@{user_name} {reply_text}"

            # Check for special mentions
            if "يوسف" in message:
                return random.choice(self.personalities["yousif"]["speech_patterns"])

            if "فراس" in message:
                return random.choice(self.personalities["firas"]["speech_patterns"])

            if "محمد" in message:
                return random.choice(self.personalities["mohammed"]["speech_patterns"])

            # Check for Iraqi slang
            for word, responses in self.iraqi_slang.items():
                if word in message:
                    return random.choice(responses)

            # Check for gaming terms
            for term, responses in self.gaming_terms.items():
                if term in message:
                    return random.choice(responses)

            # Check for study terms
            for term, responses in self.study_terms.items():
                if term in message:
                    return random.choice(responses)

            # Use OpenAI for advanced responses if available
            if openai_client:
                prompt = f"""
                أنت بوت عراقي اسمه نوط نوط. لديك الشخصيات التالية:
                - يوسف: معروف بمؤخرته الكبيرة
                - فراس: يحب المزاح على يوسف
                - محمد: يخطئ في الكتابة كثيرا

                أنت مرح، طريف، وتستخدم اللهجة العراقية. الرد يجب أن يكون قصيراً ومضحكاً.

                الرسالة: {message}

                الرد:"""

                response = openai_client.completions.create(
                    model="gpt-3.5-turbo-instruct",
                    prompt=prompt,
                    max_tokens=150,
                    temperature=0.7
                )

                return response.choices[0].text.strip()

        except Exception as e:
            logger.error(f"AI Error: {e}")
            return random.choice(["شكد؟", "ما فهمت!", "ههههه", "تمام!", "نوط نوط! 🤷‍♂️"])

    def get_user_profile(self, user_id):
        """Get or create user profile"""
        user_id = str(user_id)
        if user_id not in data['user_profiles']:
            data['user_profiles'][user_id] = {
                "name": "",
                "traits": [],
                "conversation_style": "",
                "recognized": False,
                "custom_actions": {}
            }
            save_data(data['user_profiles'], DATA_FILES['user_profiles'])
        return data['user_profiles'][user_id]

    def recognize_user(self, user_id, name):
        """Recognize a user and assign personality"""
        profile = self.get_user_profile(user_id)
        profile['name'] = name
        profile['recognized'] = True

        if name.lower() == "يوسف":
            profile['traits'] = self.personalities["yousif"]["traits"]
        elif name.lower() == "فراس":
            profile['traits'] = self.personalities["firas"]["traits"]
        elif name.lower() == "محمد":
            profile['traits'] = self.personalities["mohammed"]["traits"]
        else:
            profile['traits'] = self.personalities["default"]["traits"]

        save_data(data['user_profiles'], DATA_FILES['user_profiles'])
        return profile

# -------------------- Enhanced Music System --------------------
class AdvancedMusicSystem:
    @staticmethod
    async def search_song(query):
        """Search for music with local query processing"""
        try:
            # Clean and refine query
            query = re.sub(r'[^\w\s]', '', query)  # Remove special chars
            query = ' '.join(query.split()[:10])  # Limit to 10 words

            # Search YouTube
            ydl_opts = {
                'format': 'bestaudio/best',
                'quiet': True,
                'extract_flat': True,
                'default_search': 'ytsearch',
                'max_results': 1,
                'socket_timeout': 15,
                'noplaylist': True,
                'ignoreerrors': True,
                'no_warnings': True,
                'geo_bypass': True,
            }

            with youtube_dl.YoutubeDL(ydl_opts) as ydl:
                info = await asyncio.to_thread(
                    ydl.extract_info,
                    f"ytsearch:{query}",
                    download=False
                )

                if not info or 'entries' not in info or not info['entries']:
                    return None

                entry = info['entries'][0]
                return {
                    'url': f"https://youtu.be/{entry['id']}",
                    'title': entry.get('title', query),
                    'thumbnail': entry.get('thumbnail'),
                    'duration': entry.get('duration'),
                    'spotify_url': f"https://open.spotify.com/search/{query.replace(' ', '%20')}",
                    'deezer_url': f"https://www.deezer.com/search/{query.replace(' ', '%20')}"
                }

        except Exception as e:
            logger.error(f"Music search error: {e}")
            return None

    @staticmethod
    async def download_audio(url):
        """Download audio with enhanced error handling"""
        ydl_opts = {
            'format': 'bestaudio/best',
            'quiet': True,
            'outtmpl': 'downloads/%(title)s.%(ext)s',
            'postprocessors': [{
                'key': 'FFmpegExtractAudio',
                'preferredcodec': 'mp3',
                'preferredquality': '192',
            }],
            'retries': 3,
            'extractaudio': True,
            'nocheckcertificate': True,
            'ignoreerrors': True,
        }

        try:
            with youtube_dl.YoutubeDL(ydl_opts) as ydl:
                info = await asyncio.to_thread(
                    ydl.extract_info,
                    url,
                    download=True
                )

                filename = ydl.prepare_filename(info)
                filename = filename.replace('.webm', '.mp3').replace('.m4a', '.mp3')

                if not os.path.exists(filename) or os.path.getsize(filename) < 1024:
                    raise ValueError("Empty audio file")

                return filename, info.get('title', 'audio')
        except Exception as e:
            logger.error(f"Download error: {e}")
            return None, None

    @staticmethod
    async def download_video(url):
        """Download video with enhanced error handling"""
        ydl_opts = {
            'format': 'bestvideo[height<=720]+bestaudio/best[height<=720]',
            'quiet': True,
            'outtmpl': 'downloads/%(title)s.%(ext)s',
            'retries': 3,
            'ignoreerrors': True,
            'merge_output_format': 'mp4',
        }

        try:
            with youtube_dl.YoutubeDL(ydl_opts) as ydl:
                info = await asyncio.to_thread(
                    ydl.extract_info,
                    url,
                    download=True
                )

                filename = ydl.prepare_filename(info)
                if not os.path.exists(filename) or os.path.getsize(filename) < 1024:
                    raise ValueError("Empty video file")

                return filename, info.get('title', 'video')
        except Exception as e:
            logger.error(f"Download error: {e}")
            return None, None

# -------------------- Image Generation System --------------------
class ImageGenerator:
    @staticmethod
    async def generate_image(prompt):
        """Generate image using DALL-E"""
        try:
            if not openai_client:
                return None
                
            response = openai_client.images.generate(
                model="dall-e-2",
                prompt=prompt,
                n=1,
                size="512x512"
            )
            image_url = response.data[0].url

            # Download the image
            image_path = f"images/{datetime.now().timestamp()}.png"

            # We'll need to implement the download function
            await ImageGenerator.download_image(image_url, image_path)

            return image_path
        except Exception as e:
            logger.error(f"Image generation error: {e}")
            return None

    @staticmethod
    async def download_image(url, path):
        """Download image from URL"""
        import aiohttp
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(url) as resp:
                    if resp.status == 200:
                        with open(path, 'wb') as f:
                            f.write(await resp.read())
                        return True
        except Exception as e:
            logger.error(f"Image download error: {e}")
            return False

# -------------------- Helper Functions --------------------
def load_data(filename, default=None):
    """Load data from JSON file"""
    if default is None:
        default = {}
    try:
        if os.path.exists(filename):
            with open(filename, 'r', encoding='utf-8') as f:
                return json.load(f)
    except Exception as e:
        logger.error(f"Error reading {filename}: {e}")
    return default

def save_data(data, filename):
    """Save data to JSON file"""
    try:
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=4)
        return True
    except Exception as e:
        logger.error(f"Error saving {filename}: {e}")
        return False

async def send_typing_action(update: Update):
    """Send typing indicator"""
    try:
        await update.effective_chat.send_action(action="typing")
    except Exception as e:
        logger.error(f"Typing error: {e}")

def is_admin(user_id):
    """Check if user is admin"""
    return str(user_id) in data['settings'].get("admins", DEFAULT_ADMINS)

def register_user(user_id, username):
    """Register or update user in database"""
    user_id = str(user_id)
    data['users'][user_id] = {
        "username": username,
        "first_seen": datetime.now().isoformat(),
        "last_seen": datetime.now().isoformat(),
        "usage_count": data['users'].get(user_id, {}).get("usage_count", 0) + 1
    }
    save_data(data['users'], DATA_FILES['users'])

# -------------------- Command Handlers --------------------
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /start command"""
    await send_typing_action(update)
    user = update.effective_user
    register_user(user.id, user.username)

    welcome_msg = f"""
مرحبا {user.mention_markdown()}! أنا نوط نوط البوت الذكي! 🤖🐧

أنا بوت ذكاء اصطناعي متكامل بلهجة عراقية! يمكنك طلب أي شيء وسأساعدك!

🎵 أوامر الموسيقى:
▫️ نوط [اسم الأغنية] - لتحميل الأغاني
▫️ نوط [اسم الفيديو] - لتحميل الفيديوهات

🎨 أوامر الصور:
▫️ صورة [وصف الصورة] - لإنشاء صور بالذكاء الاصطناعي

⚡ أوامر أخرى:
▫️ /ai_on - تفعيل الذكاء الاصطناعي
▫️ /ai_off - إيقاف الذكاء الاصطناعي
▫️ /help - لعرض المساعدة
▫️ /recognize - للتعرف على مستخدم

استمتع بالتجربة! نوط نوط! 😊
"""
    await update.message.reply_markdown(welcome_msg)

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /help command"""
    help_text = """
📚 مساعدة نوط نوط البوت الذكي:

🔹 الدردشة الذكية:
- تكلم معي بشكل طبيعي وسأفهمك!
- يتعرف على الأشخاص: يوسف، فراس، محمد
- يفهم اللهجة العراقية والعربية

🔹 الموسيقى:
- "نوط [اسم الأغنية]" - لتحميل الأغاني
- "نوط [اسم الفيديو]" - لتحميل الفيديوهات

🔹 الصور:
- "صورة [وصف]" - لإنشاء صور بالذكاء الاصطناعي

🔹 المشرفين:
- /settings - إعدادات البوت
- /stats - إحصائيات البوت
- /recognize - التعرف على مستخدم

🔹 الذكاء الاصطناعي:
- /ai_on - تفعيل الذكاء الاصطناعي
- /ai_off - إيقاف الذكاء الاصطناعي

📌 ملاحظة: بعض الميزات تحتاج إلى صلاحيات مشرف
نوط نوط! 🐧
"""
    await update.message.reply_text(help_text)

async def ai_chat_on(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Enable AI chat mode"""
    data['settings']['ai_enabled'] = True
    save_data(data['settings'], DATA_FILES['settings'])
    await update.message.reply_text("💬 تم تفعيل الذكاء الاصطناعي! نوط نوط! 🐧")
    return AI_CHAT_MODE

async def ai_chat_off(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Disable AI chat mode"""
    data['settings']['ai_enabled'] = False
    save_data(data['settings'], DATA_FILES['settings'])
    await update.message.reply_text("🔇 تم إيقاف الذكاء الاصطناعي! نوط نوط! 😶")
    return ConversationHandler.END

async def recognize_user(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Start user recognition process"""
    if not is_admin(update.effective_user.id):
        await update.message.reply_text("🚫 هذا الأمر للمشرفين فقط! نوط نوط!")
        return ConversationHandler.END

    await update.message.reply_text(
        "👤 أرسل اسم المستخدم الذي تريد التعرف عليه:\n"
        "(مثال: يوسف، فراس، محمد)",
        reply_markup=ReplyKeyboardRemove()
    )
    return USER_RECOGNITION

async def handle_user_recognition(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle user recognition"""
    user_name = update.message.text
    ai = AdvancedIraqiAI()

    # Get the user being replied to or the sender
    if update.message.reply_to_message:
        user_id = update.message.reply_to_message.from_user.id
    else:
        user_id = update.message.from_user.id

    profile = ai.recognize_user(user_id, user_name)
    await update.message.reply_text(
        f"✅ تم التعرف على المستخدم {user_name}!\n"
        f"الصفات: {', '.join(profile['traits'])}\n"
        f"نوط نوط! 🐧"
    )
    return ConversationHandler.END

async def settings_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show settings menu"""
    if not is_admin(update.effective_user.id):
        await update.message.reply_text("🚫 هذا الأمر للمشرفين فقط! نوط نوط!")
        return

    keyboard = [
        [InlineKeyboardButton("تفعيل/تعطيل الذكاء الاصطناعي", callback_data="toggle_ai")],
        [InlineKeyboardButton("إضافة/حذف مشرف", callback_data="admin_manage")],
        [InlineKeyboardButton("عرض الإحصائيات", callback_data="show_stats")]
    ]

    await update.message.reply_text(
        "⚙️ إعدادات البوت: نوط نوط!",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )
    return ADMIN_SETTINGS

async def handle_music_request(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle music download requests"""
    query = update.message.text

    # Check if message starts with "نوط"
    if not query.lower().startswith("نوط"):
        return

    query = query.replace("نوط", "").strip()

    if not query:
        await update.message.reply_text("⚠️ يرجى كتابة اسم الأغنية أو الفيديو بعد 'نوط'! نوط نوط!")
        return

    msg = await update.message.reply_text(f"🔍 جاري البحث عن {'فيديو' if 'فيديو' in query else 'أغنية'}: {query}... نوط نوط!")

    try:
        song = await AdvancedMusicSystem.search_song(query)
        if not song:
            await msg.edit_text("❌ لم أتمكن من العثور على أي نتائج! حاول بكلمات أخرى. نوط نوط!")
            return

        keyboard = [
            [
                InlineKeyboardButton("🎵 حمل صوت", callback_data=f"audio_{song['url']}"),
                InlineKeyboardButton("🎬 حمل فيديو", callback_data=f"video_{song['url']}")
            ],
            [
                InlineKeyboardButton("🔗 يوتيوب", url=song['url']),
                InlineKeyboardButton("🎶 سبوتيفاي", url=song['spotify_url']),
                InlineKeyboardButton("🎧 ديزر", url=song['deezer_url'])
            ]
        ]

        await msg.edit_text(
            f"🎵 وجدت: {song['title']}\n\n"
            "اختر طريقة التحميل: نوط نوط!",
            reply_markup=InlineKeyboardMarkup(keyboard))

    except Exception as e:
        logger.error(f"Music request error: {e}")
        await msg.edit_text("حدث خطأ أثناء البحث! حاول مرة أخرى لاحقًا. نوط نوط! 😢")

async def handle_music_choice(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle music download choice"""
    query = update.callback_query
    await query.answer()

    choice, url = query.data.split('_', 1)
    await query.edit_message_text("⏳ جاري التحميل... نوط نوط!")

    try:
        if choice == 'audio':
            file_path, title = await AdvancedMusicSystem.download_audio(url)
            if file_path:
                try:
                    with open(file_path, 'rb') as audio:
                        await context.bot.send_audio(
                            chat_id=query.message.chat_id,
                            audio=audio,
                            title=title,
                            performer="نوط نوط",
                            reply_to_message_id=query.message.message_id
                        )
                finally:
                    if os.path.exists(file_path):
                        os.remove(file_path)
            else:
                await query.edit_message_text("❌ فشل تحميل الصوت! نوط نوط! 😢")

        elif choice == 'video':
            file_path, title = await AdvancedMusicSystem.download_video(url)
            if file_path:
                try:
                    with open(file_path, 'rb') as video:
                        await context.bot.send_video(
                            chat_id=query.message.chat_id,
                            video=video,
                            caption=title,
                            supports_streaming=True,
                            reply_to_message_id=query.message.message_id
                        )
                finally:
                    if os.path.exists(file_path):
                        os.remove(file_path)
            else:
                await query.edit_message_text("❌ فشل تحميل الفيديو! نوط نوط! 😢")

    except Exception as e:
        logger.error(f"Download error: {e}")
        await query.edit_message_text(f"حدث خطأ: {str(e)} نوط نوط! 😢")

async def generate_image_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle image generation command"""
    query = update.message.text

    # Check if message starts with "صورة"
    if not query.lower().startswith("صورة"):
        return

    prompt = query.replace("صورة", "").strip()

    if not prompt:
        await update.message.reply_text("⚠️ يرجى كتابة وصف الصورة بعد 'صورة'! نوط نوط!")
        return

    msg = await update.message.reply_text(f"🎨 جاري إنشاء الصورة: {prompt}... نوط نوط!")

    try:
        image_path = await ImageGenerator.generate_image(prompt)
        if image_path:
            with open(image_path, 'rb') as photo:
                await context.bot.send_photo(
                    chat_id=update.effective_chat.id,
                    photo=photo,
                    caption=f"الصورة المطلوبة: {prompt}\nنوط نوط! 🐧",
                    reply_to_message_id=update.message.message_id
                )
            os.remove(image_path)
        else:
            await msg.edit_text("❌ فشل إنشاء الصورة! نوط نوط! 😢")
    except Exception as e:
        logger.error(f"Image generation error: {e}")
        await msg.edit_text(f"حدث خطأ: {str(e)} نوط نوط! 😢")

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle all incoming messages"""
    try:
        user = update.effective_user
        register_user(user.id, user.username)

        # Check if AI mode is enabled
        if not data['settings'].get('ai_enabled', True):
            return

        # Check for music commands
        if update.message.text.lower().startswith("نوط"):
            return await handle_music_request(update, context)

        # Check for image generation
        if update.message.text.lower().startswith("صورة"):
            return await generate_image_command(update, context)

        # Check for direct commands
        if update.message.text.startswith("قول ") or update.message.text.startswith("رد على "):
            ai = AdvancedIraqiAI()
            response = await ai.generate_response(user.id, update.message.text, context)
            await update.message.reply_text(response)
            return

        # Use advanced AI for other messages
        await send_typing_action(update)
        ai = AdvancedIraqiAI()
        response = await ai.generate_response(user.id, update.message.text)
        await update.message.reply_text(response)

    except Exception as e:
        logger.error(f"Message error: {e}")
        await update.message.reply_text("حدث خطأ ما! حاول مرة أخرى. نوط نوط! 😢")

async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Cancel any ongoing conversation"""
    await update.message.reply_text("🚫 تم إلغاء الأمر الحالي! نوط نوط!")
    return ConversationHandler.END

async def error_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle errors"""
    logger.error(f"Update {update} caused error {context.error}")

    try:
        if update and update.effective_message:
            await update.effective_message.reply_text(
                "⚠️ حدث خطأ غير متوقع! يرجى المحاولة مرة أخرى لاحقًا. نوط نوط! 😢"
            )
    except:
        pass

# -------------------- Bot Setup --------------------
def main():
    # Load data
    global data
    data = {name: load_data(file) for name, file in DATA_FILES.items()}

    # Initialize settings if empty
    if not data['settings']:
        data['settings'] = {
            "admins": DEFAULT_ADMINS,
            "ai_enabled": True,
            "music_enabled": True,
            "image_gen_enabled": True
        }
        save_data(data['settings'], DATA_FILES['settings'])

    # Create bot with persistence
    persistence = PicklePersistence(filepath='data/bot_data.pickle')
    app = Application.builder().token(TOKEN).persistence(persistence).build()

    # Add conversation handlers
    ai_conv_handler = ConversationHandler(
        entry_points=[CommandHandler('ai_on', ai_chat_on)],
        states={
            AI_CHAT_MODE: [MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message)],
        },
        fallbacks=[CommandHandler('ai_off', ai_chat_off)],
    )

    recognize_conv_handler = ConversationHandler(
        entry_points=[CommandHandler('recognize', recognize_user)],
        states={
            USER_RECOGNITION: [MessageHandler(filters.TEXT & ~filters.COMMAND, handle_user_recognition)],
        },
        fallbacks=[CommandHandler('cancel', cancel)],
    )

    settings_conv_handler = ConversationHandler(
        entry_points=[CommandHandler('settings', settings_menu)],
        states={
            ADMIN_SETTINGS: [
                CallbackQueryHandler(ai_chat_on, pattern="^toggle_ai$"),
                CallbackQueryHandler(recognize_user, pattern="^admin_manage$"),
                CallbackQueryHandler(handle_message, pattern="^show_stats$")
            ],
        },
        fallbacks=[CommandHandler('cancel', cancel)],
    )

    # Add handlers
    app.add_handler(ai_conv_handler)
    app.add_handler(recognize_conv_handler)
    app.add_handler(settings_conv_handler)
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CommandHandler("ai_off", ai_chat_off))
    app.add_handler(CommandHandler("stats", handle_message))
    app.add_handler(CallbackQueryHandler(handle_music_choice))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

    # Add error handler
    app.add_error_handler(error_handler)

    # Start bot
    logger.info("Starting Advanced Noot Noot Bot...")
    app.run_polling()
    logger.info("✅ Advanced Noot Noot Bot is running!")

if __name__ == '__main__':
    # Create data files if they don't exist
    for file in DATA_FILES.values():
        if not os.path.exists(file):
            if file == 'music_history.json':
                save_data({"history": []}, file)
            elif file == 'conversations.json':
                save_data({}, file)
            elif file == 'settings.json':
                save_data({
                    "admins": DEFAULT_ADMINS,
                    "ai_enabled": True,
                    "music_enabled": True,
                    "image_gen_enabled": True
                }, file)
            else:
                save_data({}, file)

    main()
