import os
import logging
import json
import asyncio
import re
import requests
from datetime import datetime
import yt_dlp as youtube_dl
from telegram import (
    Update,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    InputFile
)
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    ConversationHandler,
    filters,
    CallbackQueryHandler
)

# -------------------- الإعدادات الأساسية --------------------
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO,
    filename='bot.log'
)
logger = logging.getLogger(__name__)

TOKEN = "6537001426:AAG5DAVehm3BPOxhMbuFEjQ9mE0Q9ClieNw"

# تعريف حالات المحادثة
(
    WAITING_RESPONSE, WAITING_TYPE, WAITING_CONTENT,
    WAITING_STICKER_RESPONSE, WAITING_STICKER_TYPE, WAITING_STICKER_CONTENT,
    WAITING_STICKER_CREATION, WAITING_STICKER_PACK, WAITING_STICKER_EMOJI,
    WAITING_ADMIN_ID, WAITING_RESPONSE_CONDITION, WAITING_RESPONSE_TIME,
    WAITING_RESPONSE_LIMIT, WAITING_RESPONSE_GROUP
) = range(14)

# ملفات البيانات
DATA_FILES = {
    'responses': 'responses.json',
    'admins': 'admins.json',
    'users': 'users.json',
    'music_history': 'music_history.json',
    'sticker_responses': 'sticker_responses.json',
    'sticker_packs': 'sticker_packs.json',
    'features': 'features.json',
    'response_stats': 'response_stats.json'
}

# المشرفين الأساسيين
DEFAULT_ADMINS = ["1438059663", "7604169081", "5549148010"]

# البيانات العامة
data = {}

# -------------------- نظام الموسيقى العراقي المحسن --------------------
class EnhancedMusicSystem:
    @staticmethod
    async def search_song(query):
        """بحث متقدم عن الأغاني مع دعم كلمات الأغاني"""
        query = re.sub(r'(نوط موسيقى|نوطي)', '', query, flags=re.IGNORECASE).strip()
        
        ydl_opts = {
            'format': 'bestaudio/best',
            'quiet': True,
            'extract_flat': True,
            'default_search': 'ytsearch5',
            'socket_timeout': 15,
            'noplaylist': True,
            'ignoreerrors': True,
            'no_warnings': True,
            'geo_bypass': True,
            'source_address': '0.0.0.0',
            'youtube_include_dash_manifest': False,
        }
        
        try:
            with youtube_dl.YoutubeDL(ydl_opts) as ydl:
                info = await asyncio.to_thread(
                    ydl.extract_info,
                    f"ytsearch:{query}",
                    download=False
                )
                
                if not info or 'entries' not in info or not info['entries']:
                    return None
                
                results = []
                for entry in info['entries']:
                    if not entry:
                        continue
                        
                    song_data = {
                        'url': f"https://youtu.be/{entry['id']}",
                        'title': entry.get('title', query),
                        'thumbnail': entry.get('thumbnail'),
                        'duration': entry.get('duration'),
                        'artist': entry.get('artist', 'غير معروف'),
                        'spotify_url': f"https://open.spotify.com/search/{query.replace(' ', '%20')}",
                        'view_count': entry.get('view_count', 0),
                        'likes': entry.get('like_count', 0),
                        'dislikes': entry.get('dislike_count', 0),
                        'description': entry.get('description', '')
                    }
                    
                    # البحث عن كلمات الأغنية
                    try:
                        lyrics = await EnhancedMusicSystem.get_lyrics(song_data['title'])
                        song_data['lyrics'] = lyrics
                    except Exception as e:
                        logger.error(f"خطأ بالحصول على كلمات الأغنية: {e}")
                        song_data['lyrics'] = None
                    
                    results.append(song_data)
                
                return results if results else None
                
        except Exception as e:
            logger.error(f"خطأ بالبحث: {e}")
            return None

    @staticmethod
    async def get_lyrics(query):
        """الحصول على كلمات الأغنية من الإنترنت"""
        try:
            response = requests.get(
                f"https://api.lyrics.ovh/v1/{query}",
                timeout=10
            )
            if response.status_code == 200:
                lyrics = response.json().get('lyrics', '')
                if lyrics:
                    return lyrics
                
            # محاولة مصدر آخر إذا فشل الأول
            response = requests.get(
                f"https://some-random-api.ml/lyrics?title={query}",
                timeout=10
            )
            if response.status_code == 200:
                lyrics = response.json().get('lyrics', '')
                if lyrics:
                    return lyrics
                
            return "⚠️ لم أتمكن من العثور على كلمات هذه الأغنية\nيمكنك البحث في جوجل:\n" \
                   f"https://www.google.com/search?q={query.replace(' ', '+')}+كلمات"
        except Exception as e:
            logger.error(f"خطأ بالحصول على كلمات الأغنية: {e}")
            return None

    @staticmethod
    async def download_audio(url, quality='192'):
        """تحميل الصوت بجودة عالية مع ضمان وجود الصوت"""
        ydl_opts = {
            'format': 'bestaudio/best',
            'quiet': True,
            'outtmpl': 'downloads/%(title)s.%(ext)s',
            'postprocessors': [{
                'key': 'FFmpegExtractAudio',
                'preferredcodec': 'mp3',
                'preferredquality': quality,
            }],
            'retries': 3,
            'fragment_retries': 3,
            'extractaudio': True,
            'audioformat': 'mp3',
            'nocheckcertificate': True,
            'ignoreerrors': True,
            'logtostderr': False,
            'no_warnings': True,
            'socket_timeout': 15,
            'source_address': '0.0.0.0',
            'http_chunk_size': 1048576,
            'continuedl': True,
            'noprogress': True,
            'audioquality': '0',
            'prefer_ffmpeg': True,
            'keepvideo': False,
            'verbose': False
        }
        
        try:
            if not os.path.exists('downloads'):
                os.makedirs('downloads')
                
            with youtube_dl.YoutubeDL(ydl_opts) as ydl:
                info = await asyncio.to_thread(
                    ydl.extract_info,
                    url,
                    download=True
                )
                
                filename = ydl.prepare_filename(info)
                if not os.path.exists(filename):
                    filename = filename.replace('.webm', '.mp3').replace('.m4a', '.mp3')
                
                if os.path.getsize(filename) < 1024:
                    raise ValueError("الملف الصوتي فارغ أو تالف")
                
                return filename, info.get('title', 'صوت')
        except Exception as e:
            logger.error(f"خطأ بتحميل الصوت: {e}")
            return None, None

    @staticmethod
    async def download_video(url, quality='720'):
        """تحميل الفيديو بجودة متوسطة مع ضمان وجود الصوت"""
        ydl_opts = {
            'format': f'bestvideo[height<={quality}]+bestaudio/best[height<={quality}]',
            'quiet': True,
            'outtmpl': 'downloads/%(title)s.%(ext)s',
            'retries': 3,
            'fragment_retries': 3,
            'nocheckcertificate': True,
            'ignoreerrors': True,
            'logtostderr': False,
            'no_warnings': True,
            'socket_timeout': 15,
            'source_address': '0.0.0.0',
            'http_chunk_size': 1048576,
            'continuedl': True,
            'noprogress': True,
            'merge_output_format': 'mp4',
            'prefer_ffmpeg': True,
            'verbose': False
        }
        
        try:
            if not os.path.exists('downloads'):
                os.makedirs('downloads')
                
            with youtube_dl.YoutubeDL(ydl_opts) as ydl:
                info = await asyncio.to_thread(
                    ydl.extract_info,
                    url,
                    download=True
                )
                
                filename = ydl.prepare_filename(info)
                if os.path.getsize(filename) < 1024:
                    raise ValueError("ملف الفيديو فارغ أو تالف")
                
                return filename, info.get('title', 'فيديو')
        except Exception as e:
            logger.error(f"خطأ بتحميل الفيديو: {e}")
            return None, None

# -------------------- نظام الميمز --------------------
class MemeSystem:
    @staticmethod
    async def search_meme(query):
        """بحث عن الميمز في اليوتيوب"""
        query = re.sub(r'ميمز\+', '', query, flags=re.IGNORECASE).strip()
        
        ydl_opts = {
            'format': 'bestvideo[height<=720]+bestaudio/best[height<=720]',
            'quiet': True,
            'extract_flat': True,
            'default_search': 'ytsearch',
            'max_results': 1,
            'socket_timeout': 15,
            'noplaylist': True,
            'ignoreerrors': True,
            'no_warnings': True,
            'geo_bypass': True,
            'source_address': '0.0.0.0',
            'youtube_include_dash_manifest': False,
        }
        
        try:
            with youtube_dl.YoutubeDL(ydl_opts) as ydl:
                info = await asyncio.to_thread(
                    ydl.extract_info,
                    f"ytsearch:{query}",
                    download=False
                )
                
                if not info or 'entries' not in info or not info['entries']:
                    return None
                
                entry = info['entries'][0]
                meme_data = {
                    'url': f"https://youtu.be/{entry['id']}",
                    'title': entry.get('title', query),
                    'thumbnail': entry.get('thumbnail'),
                    'duration': entry.get('duration'),
                    'views': entry.get('view_count', 0),
                    'likes': entry.get('like_count', 0)
                }

                return meme_data
        except Exception as e:
            logger.error(f"خطأ بالبحث عن الميمز: {e}")
            return None

# -------------------- نظام تحويل المحتوى إلى ستيكر --------------------
class StickerConverter:
    @staticmethod
    async def convert_to_sticker(update: Update, context: ContextTypes.DEFAULT_TYPE, file_path: str, is_video: bool):
        """تحويل الملف إلى ستيكر وإرساله مباشرة مع خيارات"""
        try:
            msg = await update.message.reply_text("🔄 جاري تحويل المحتوى إلى ستيكر...")
            
            if is_video:
                output_path = file_path.rsplit('.', 1)[0] + '.webm'
                
                cmd = [
                    'ffmpeg', '-i', file_path,
                    '-vf', 'scale=512:512:force_original_aspect_ratio=decrease,format=yuva420p',
                    '-c:v', 'libvpx-vp9',
                    '-b:v', '500k',
                    '-an',
                    '-fs', '512K',
                    '-t', '5',
                    '-y', output_path
                ]
                
                process = await asyncio.create_subprocess_exec(
                    *cmd,
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE
                )
                
                stdout, stderr = await process.communicate()
                
                if not os.path.exists(output_path):
                    logger.error(f"فشل تحويل الفيديو: {stderr.decode()}")
                    raise ValueError("فشل في تحويل الفيديو")
                
                with open(output_path, 'rb') as f:
                    sticker_msg = await context.bot.send_sticker(
                        chat_id=update.effective_chat.id,
                        sticker=f,
                        reply_to_message_id=update.message.message_id
                    )
                
                context.user_data['sticker_file'] = {
                    'file_id': sticker_msg.sticker.file_id,
                    'is_video': True,
                    'file_path': output_path
                }
                
            else:
                output_path = file_path.rsplit('.', 1)[0] + '.png'
                
                cmd = [
                    'ffmpeg', '-i', file_path,
                    '-vf', 'scale=512:512:force_original_aspect_ratio=decrease,format=rgba',
                    '-y', output_path
                ]
                
                process = await asyncio.create_subprocess_exec(
                    *cmd,
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE
                )
                
                stdout, stderr = await process.communicate()
                
                if not os.path.exists(output_path):
                    logger.error(f"فشل تحويل الصورة: {stderr.decode()}")
                    raise ValueError("فشل في تحويل الصورة")
                
                with open(output_path, 'rb') as f:
                    sticker_msg = await context.bot.send_sticker(
                        chat_id=update.effective_chat.id,
                        sticker=f,
                        reply_to_message_id=update.message.message_id
                    )
                
                context.user_data['sticker_file'] = {
                    'file_id': sticker_msg.sticker.file_id,
                    'is_video': False,
                    'file_path': output_path
                }
            
            await msg.delete()
            
            keyboard = [
                [
                    InlineKeyboardButton("➕ إضافة إلى حزمة", callback_data="add_to_pack"),
                    InlineKeyboardButton("❌ إلغاء", callback_data="cancel_sticker")
                ]
            ]
            
            await context.bot.send_message(
                chat_id=update.effective_chat.id,
                text="🎨 اختر ما تريد فعله بالستيكر:",
                reply_markup=InlineKeyboardMarkup(keyboard),
                reply_to_message_id=sticker_msg.message_id
            )
            
        except Exception as e:
            logger.error(f"خطأ في تحويل المحتوى إلى ستيكر: {e}")
            await update.message.reply_text("⚠️ حدث خطأ أثناء التحويل! يرجى المحاولة مرة أخرى.")
        finally:
            if os.path.exists(file_path):
                os.remove(file_path)

    @staticmethod
    async def add_to_pack(update: Update, context: ContextTypes.DEFAULT_TYPE):
        query = update.callback_query
        await query.answer()
        
        await query.edit_message_text("🖼️ أرسل لي ستيكر من الحزمة التي تريد الإضافة إليها:")
        return WAITING_STICKER_PACK

    @staticmethod
    async def handle_sticker_pack(update: Update, context: ContextTypes.DEFAULT_TYPE):
        if not update.message.sticker:
            await update.message.reply_text("⚠️ يرجى إرسال ستيكر من الحزمة المراد الإضافة إليها!")
            return WAITING_STICKER_PACK
        
        sticker = update.message.sticker
        pack_name = sticker.set_name
        
        if not pack_name:
            await update.message.reply_text("⚠️ هذا الستيكر ليس جزءًا من أي حزمة!")
            return ConversationHandler.END
        
        context.user_data['sticker_pack'] = pack_name
        
        await update.message.reply_text("😊 اختر إيموجي يعبر عن هذا الستيكر:")
        return WAITING_STICKER_EMOJI

    @staticmethod
    async def handle_sticker_emoji(update: Update, context: ContextTypes.DEFAULT_TYPE):
        if not update.message.text or len(update.message.text) > 2:
            await update.message.reply_text("⚠️ يرجى إرسال إيموجي واحد فقط!")
            return WAITING_STICKER_EMOJI
        
        emoji = update.message.text
        
        try:
            sticker_file = context.user_data['sticker_file']
            pack_name = context.user_data['sticker_pack']
            
            await context.bot.add_sticker_to_set(
                user_id=update.effective_user.id,
                name=pack_name,
                emojis=emoji,
                png_sticker=sticker_file['file_id'] if not sticker_file['is_video'] else None,
                tgs_sticker=None,
                webm_sticker=sticker_file['file_id'] if sticker_file['is_video'] else None
            )
            
            await update.message.reply_text(f"✅ تمت إضافة الستيكر إلى الحزمة {pack_name} بنجاح!")
            
        except Exception as e:
            logger.error(f"خطأ بإضافة الستيكر للحزمة: {e}")
            await update.message.reply_text(f"⚠️ حدث خطأ أثناء إضافة الستيكر للحزمة! تأكد أن الحزمة ملكك.\n\n{str(e)}")
        
        if 'sticker_file' in context.user_data and os.path.exists(context.user_data['sticker_file']['file_path']):
            os.remove(context.user_data['sticker_file']['file_path'])
        
        return ConversationHandler.END

    @staticmethod
    async def cancel_sticker(update: Update, context: ContextTypes.DEFAULT_TYPE):
        query = update.callback_query
        await query.answer()
        
        await query.edit_message_text("🚫 تم إلغاء الأمر!")
        
        if 'sticker_file' in context.user_data and os.path.exists(context.user_data['sticker_file']['file_path']):
            os.remove(context.user_data['sticker_file']['file_path'])
        
        return ConversationHandler.END

# -------------------- نظام الردود المحسن مع 15 ميزة جديدة --------------------
class ResponseSystem:
    @staticmethod
    def load_responses():
        try:
            if os.path.exists(DATA_FILES['responses']):
                with open(DATA_FILES['responses'], 'r', encoding='utf-8') as f:
                    return json.load(f)
        except Exception as e:
            logger.error(f"خطأ بقراءة ملف الردود: {e}")
        return {}

    @staticmethod
    def save_responses(responses):
        try:
            with open(DATA_FILES['responses'], 'w', encoding='utf-8') as f:
                json.dump(responses, f, ensure_ascii=False, indent=4)
            return True
        except Exception as e:
            logger.error(f"خطأ بحفظ ملف الردود: {e}")
            return False

    @staticmethod
    def load_response_stats():
        try:
            if os.path.exists(DATA_FILES['response_stats']):
                with open(DATA_FILES['response_stats'], 'r', encoding='utf-8') as f:
                    return json.load(f)
        except Exception as e:
            logger.error(f"خطأ بقراءة ملف إحصائيات الردود: {e}")
        return {}

    @staticmethod
    def save_response_stats(stats):
        try:
            with open(DATA_FILES['response_stats'], 'w', encoding='utf-8') as f:
                json.dump(stats, f, ensure_ascii=False, indent=4)
            return True
        except Exception as e:
            logger.error(f"خطأ بحفظ ملف إحصائيات الردود: {e}")
            return False

    @staticmethod
    async def add_response(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        if not is_admin(update.effective_user.id):
            await update.message.reply_text("🚫 هذا الأمر للمشرفين فقط!")
            return ConversationHandler.END
        
        keyboard = [
            [InlineKeyboardButton("إلغاء الأمر", callback_data="cancel_command")]
        ]
        
        await update.message.reply_text(
            "📝 اكتب الكلمة أو الجملة اللي تريد أضيف لها رد:",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
        return WAITING_RESPONSE

    @staticmethod
    async def get_response_text(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        context.user_data['trigger'] = update.message.text
        
        keyboard = [
            [
                InlineKeyboardButton("رسالة", callback_data="type_text"),
                InlineKeyboardButton("صورة", callback_data="type_photo")
            ],
            [
                InlineKeyboardButton("فيديو", callback_data="type_video"),
                InlineKeyboardButton("صوت", callback_data="type_voice")
            ],
            [
                InlineKeyboardButton("ستيكر", callback_data="type_sticker"),
                InlineKeyboardButton("GIF", callback_data="type_gif")
            ],
            [
                InlineKeyboardButton("ملف", callback_data="type_document"),
                InlineKeyboardButton("موقع", callback_data="type_location")
            ],
            [
                InlineKeyboardButton("إضافة شروط", callback_data="add_condition"),
                InlineKeyboardButton("إلغاء الأمر", callback_data="cancel_command")
            ]
        ]
        
        await update.message.reply_text(
            "🎚️ اختر نوع الرد الذي تريد إضافته:",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
        return WAITING_TYPE

    @staticmethod
    async def get_response_type(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        query = update.callback_query
        await query.answer()
        
        type_map = {
            "type_text": "رسالة",
            "type_photo": "صورة",
            "type_video": "فيديو",
            "type_voice": "صوت",
            "type_sticker": "ستيكر",
            "type_gif": "gif",
            "type_document": "ملف",
            "type_location": "موقع"
        }
        
        if query.data == "cancel_command":
            await query.edit_message_text("🚫 تم إلغاء الأمر!")
            return ConversationHandler.END
        
        if query.data == "add_condition":
            await query.edit_message_text(
                "⚙️ اختر نوع الشرط الذي تريد إضافته للرد:\n\n"
                "1. وقت محدد (مثال: من 8 صباحا إلى 5 مساء)\n"
                "2. حد استخدام (مثال: 5 مرات لكل مستخدم)\n"
                "3. مجموعة محددة\n"
                "4. بدون شروط",
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton("الوقت", callback_data="condition_time")],
                    [InlineKeyboardButton("حد الاستخدام", callback_data="condition_limit")],
                    [InlineKeyboardButton("المجموعة", callback_data="condition_group")],
                    [InlineKeyboardButton("بدون شروط", callback_data="no_condition")]
                ])
            )
            return WAITING_RESPONSE_CONDITION
        
        context.user_data['response_type'] = type_map[query.data]
        
        keyboard = [
            [InlineKeyboardButton("إلغاء الأمر", callback_data="cancel_command")]
        ]
        
        await query.edit_message_text(
            f"حاضر، الحين أرسلي {type_map[query.data]} عشان أستخدمه كرد:",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
        return WAITING_CONTENT

    @staticmethod
    async def get_response_condition(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        query = update.callback_query
        await query.answer()
        
        if query.data == "no_condition":
            context.user_data['conditions'] = None
            await query.edit_message_text("✅ لن يتم تطبيق أي شروط على هذا الرد")
            return await ResponseSystem.get_response_text(update, context)
        
        if query.data == "condition_time":
            await query.edit_message_text(
                "⏰ أرسل وقت البدء والانتهاء للرد (مثال: 8:00-17:00):"
            )
            return WAITING_RESPONSE_TIME
        
        if query.data == "condition_limit":
            await query.edit_message_text(
                "🔢 أرسل عدد المرات المسموح بها لكل مستخدم (مثال: 5):"
            )
            return WAITING_RESPONSE_LIMIT
        
        if query.data == "condition_group":
            await query.edit_message_text(
                "👥 أرسل معرف المجموعة التي يقتصر عليها الرد:"
            )
            return WAITING_RESPONSE_GROUP
        
        return ConversationHandler.END

    @staticmethod
    async def get_response_time_condition(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        time_range = update.message.text
        if not re.match(r'^\d{1,2}:\d{2}-\d{1,2}:\d{2}$', time_range):
            await update.message.reply_text("⚠️ الصيغة غير صحيحة! استخدم الصيغة 8:00-17:00")
            return WAITING_RESPONSE_TIME
        
        start_time, end_time = time_range.split('-')
        context.user_data['conditions'] = {
            'time': {'start': start_time, 'end': end_time}
        }
        
        await update.message.reply_text(f"✅ تم تعيين وقت الرد من {start_time} إلى {end_time}")
        return await ResponseSystem.get_response_text(update, context)

    @staticmethod
    async def get_response_limit_condition(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        try:
            limit = int(update.message.text)
            if limit <= 0:
                raise ValueError
                
            context.user_data['conditions'] = {
                'limit': limit
            }
            
            await update.message.reply_text(f"✅ تم تعيين حد الاستخدام إلى {limit} مرات لكل مستخدم")
            return await ResponseSystem.get_response_text(update, context)
        except:
            await update.message.reply_text("⚠️ الرقم غير صالح! يرجى إدخال رقم صحيح موجب")
            return WAITING_RESPONSE_LIMIT

    @staticmethod
    async def get_response_group_condition(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        group_id = update.message.text
        if not group_id.startswith('-') and not group_id.lstrip('-').isdigit():
            await update.message.reply_text("⚠️ معرف المجموعة غير صالح! يرجى إدخال معرف مجموعة صحيح")
            return WAITING_RESPONSE_GROUP
        
        context.user_data['conditions'] = {
            'group_id': group_id
        }
        
        await update.message.reply_text(f"✅ تم تعيين الرد للمجموعة {group_id} فقط")
        return await ResponseSystem.get_response_text(update, context)

    @staticmethod
    async def get_response_content(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        trigger = context.user_data['trigger']
        response_type = context.user_data['response_type']
        content = None
        conditions = context.user_data.get('conditions', {})
        
        try:
            if response_type == 'رسالة':
                content = update.message.text
            elif response_type == 'صورة':
                if update.message.photo:
                    content = update.message.photo[-1].file_id
                elif update.message.document and 'image' in update.message.document.mime_type:
                    content = update.message.document.file_id
                else:
                    raise ValueError("أرسل صورة صالحة")
            elif response_type == 'فيديو':
                if update.message.video:
                    content = update.message.video.file_id
                elif update.message.document and 'video' in update.message.document.mime_type:
                    content = update.message.document.file_id
                else:
                    raise ValueError("أرسل فيديو صالح")
            elif response_type == 'صوت':
                if update.message.voice:
                    content = update.message.voice.file_id
                elif update.message.audio:
                    content = update.message.audio.file_id
                else:
                    raise ValueError("أرسل ملف صوتي صالح")
            elif response_type == 'ستيكر':
                if update.message.sticker:
                    content = update.message.sticker.file_id
                else:
                    raise ValueError("أرسل ستيكر صالح")
            elif response_type == 'gif':
                if update.message.animation:
                    content = update.message.animation.file_id
                elif update.message.document and update.message.document.mime_type == 'video/mp4':
                    content = update.message.document.file_id
                else:
                    raise ValueError("أرسل ملف GIF صالح")
            elif response_type == 'ملف':
                if update.message.document:
                    content = update.message.document.file_id
                else:
                    raise ValueError("أرسل ملف صالح")
            elif response_type == 'موقع':
                if update.message.location:
                    content = {
                        'latitude': update.message.location.latitude,
                        'longitude': update.message.location.longitude
                    }
                else:
                    raise ValueError("أرسل موقع صالح")
            
            if not content:
                raise ValueError("المحتوى غير صحيح")
            
            responses = ResponseSystem.load_responses()
            responses[trigger] = {
                'type': response_type,
                'content': content,
                'created_at': datetime.now().isoformat(),
                'created_by': update.effective_user.id,
                'conditions': conditions,
                'usage_count': 0
            }
            
            if ResponseSystem.save_responses(responses):
                await update.message.reply_text(f"✅ تم حفظ الرد لـ '{trigger}' بنجاح!")
            else:
                await update.message.reply_text("⚠️ يا مالطيف! مشكلة بحفظ الرد!")
            
        except Exception as e:
            logger.error(f"مشكلة بحفظ الرد: {e}")
            await update.message.reply_text(f"⚠️ يا هبل! {str(e)}")
        
        return ConversationHandler.END

    @staticmethod
    async def list_responses(update: Update, context: ContextTypes.DEFAULT_TYPE):
        responses = ResponseSystem.load_responses()
        if not responses:
            await update.message.reply_text("⚠️ ماكو ردود محفوظة!")
            return
        
        stats = ResponseSystem.load_response_stats()
        
        message = "📋 قائمة الردود:\n\n"
        for i, (trigger, response) in enumerate(responses.items(), 1):
            usage = stats.get(trigger, 0)
            conditions = []
            
            if response.get('conditions'):
                if 'time' in response['conditions']:
                    conditions.append(f"⏰ {response['conditions']['time']['start']}-{response['conditions']['time']['end']}")
                if 'limit' in response['conditions']:
                    conditions.append(f"🔢 {response['conditions']['limit']} مرات")
                if 'group_id' in response['conditions']:
                    conditions.append(f"👥 {response['conditions']['group_id']}")
            
            cond_text = " | ".join(conditions) if conditions else "بدون شروط"
            
            message += f"{i}. {trigger[:20]}... ({response['type']}) - استخدام: {usage} - {cond_text}\n"
        
        keyboard = [
            [InlineKeyboardButton("إغلاق القائمة", callback_data="close_list")]
        ]
        
        await update.message.reply_text(
            message,
            reply_markup=InlineKeyboardMarkup(keyboard)
        )

    @staticmethod
    async def delete_response(update: Update, context: ContextTypes.DEFAULT_TYPE):
        if not is_admin(update.effective_user.id):
            await update.message.reply_text("🚫 هذا الأمر للمشرفين فقط!")
            return
        
        responses = ResponseSystem.load_responses()
        
        if not context.args:
            if not responses:
                await update.message.reply_text("⚠️ ماكو ردود محفوظة!")
                return
            
            keyboard = []
            for trigger in list(responses.keys())[:50]:
                keyboard.append([InlineKeyboardButton(
                    f"حذف: {trigger[:20]}...",
                    callback_data=f"delete_res_{trigger}"
                )])
            
            keyboard.append([InlineKeyboardButton("إغلاق القائمة", callback_data="close_list")])
            
            await update.message.reply_text(
                "📋 اختر الرد الذي تريد حذفه:",
                reply_markup=InlineKeyboardMarkup(keyboard)
            )
            return
        
        trigger = ' '.join(context.args)
        if trigger in responses:
            del responses[trigger]
            if ResponseSystem.save_responses(responses):
                await update.message.reply_text(f"✅ تم حذف الرد لـ '{trigger}'!")
            else:
                await update.message.reply_text("⚠️ يا مالطيف! مشكلة بالحذف!")
        else:
            await update.message.reply_text("⚠️ هذا النص ماكو له رد!")

    @staticmethod
    async def delete_response_button(update: Update, context: ContextTypes.DEFAULT_TYPE):
        query = update.callback_query
        await query.answer()
        
        if query.data.startswith('delete_res_'):
            trigger = query.data[11:]
            responses = ResponseSystem.load_responses()
            if trigger in responses:
                del responses[trigger]
                if ResponseSystem.save_responses(responses):
                    await query.edit_message_text(f"✅ تم حذف الرد لـ '{trigger}'!")
                else:
                    await query.edit_message_text("⚠️ يا مالطيف! مشكلة بالحذف!")
            else:
                await query.edit_message_text("⚠️ هذا النص ماكو له رد!")
        elif query.data == "close_list":
            await query.delete_message()
        
        return ConversationHandler.END

    @staticmethod
    def check_response_conditions(response, user_id, chat_id):
        """التحقق من شروط الرد"""
        conditions = response.get('conditions', {})
        
        # التحقق من شرط الوقت
        if 'time' in conditions:
            now = datetime.now().time()
            start = datetime.strptime(conditions['time']['start'], "%H:%M").time()
            end = datetime.strptime(conditions['time']['end'], "%H:%M").time()
            
            if not (start <= now <= end):
                return False
        
        # التحقق من شرط المجموعة
        if 'group_id' in conditions and str(chat_id) != str(conditions['group_id']):
            return False
        
        # التحقق من حد الاستخدام
        if 'limit' in conditions:
            stats = ResponseSystem.load_response_stats()
            user_stats = stats.get('user_stats', {}).get(str(user_id), {})
            usage = user_stats.get('counts', {}).get(response['trigger'], 0)
            
            if usage >= conditions['limit']:
                return False
        
        return True

    @staticmethod
    def update_response_stats(trigger, user_id):
        """تحديث إحصائيات استخدام الرد"""
        stats = ResponseSystem.load_response_stats()
        
        # زيادة العداد العام
        stats[trigger] = stats.get(trigger, 0) + 1
        
        # زيادة عداد المستخدم
        if 'user_stats' not in stats:
            stats['user_stats'] = {}
            
        if str(user_id) not in stats['user_stats']:
            stats['user_stats'][str(user_id)] = {'counts': {}}
            
        if 'counts' not in stats['user_stats'][str(user_id)]:
            stats['user_stats'][str(user_id)]['counts'] = {}
            
        stats['user_stats'][str(user_id)]['counts'][trigger] = stats['user_stats'][str(user_id)]['counts'].get(trigger, 0) + 1
        
        ResponseSystem.save_response_stats(stats)

    @staticmethod
    async def handle_text_response(update: Update, context: ContextTypes.DEFAULT_TYPE):
        responses = ResponseSystem.load_responses()
        text = update.message.text
        
        if text in responses:
            response = responses[text]
            
            # التحقق من الشروط
            if not ResponseSystem.check_response_conditions(response, update.effective_user.id, update.effective_chat.id):
                return
            
            try:
                # تحديث الإحصائيات
                ResponseSystem.update_response_stats(text, update.effective_user.id)
                
                if response['type'] == 'رسالة':
                    await update.message.reply_text(response['content'])
                elif response['type'] == 'صورة':
                    await update.message.reply_photo(response['content'])
                elif response['type'] == 'فيديو':
                    await update.message.reply_video(response['content'])
                elif response['type'] == 'صوت':
                    await update.message.reply_voice(response['content'])
                elif response['type'] == 'ستيكر':
                    await update.message.reply_sticker(response['content'])
                elif response['type'] == 'gif':
                    await update.message.reply_animation(response['content'])
                elif response['type'] == 'ملف':
                    await update.message.reply_document(response['content'])
                elif response['type'] == 'موقع':
                    loc = response['content']
                    await update.message.reply_location(
                        latitude=loc['latitude'],
                        longitude=loc['longitude']
                    )
            except Exception as e:
                logger.error(f"خطأ بإرسال الرد: {e}")

# -------------------- نظام الرد على الستيكرات --------------------
async def add_sticker_response(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    if not is_admin(update.effective_user.id):
        await update.message.reply_text("🚫 هذا الأمر للمشرفين فقط!")
        return ConversationHandler.END
    
    keyboard = [
        [InlineKeyboardButton("إلغاء الأمر", callback_data="cancel_command")]
    ]
    
    await update.message.reply_text(
        "🖼️ أرسل لي الستيكر اللي تريد تضيف له رد:",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )
    return WAITING_STICKER_RESPONSE

async def get_sticker_for_response(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    if not update.message.sticker:
        await update.message.reply_text("⚠️ لازم ترسل ستيكر!")
        return WAITING_STICKER_RESPONSE
    
    context.user_data['sticker_id'] = update.message.sticker.file_id
    
    keyboard = [
        [
            InlineKeyboardButton("رسالة", callback_data="sticker_type_text"),
            InlineKeyboardButton("صورة", callback_data="sticker_type_photo")
        ],
        [
            InlineKeyboardButton("فيديو", callback_data="sticker_type_video"),
            InlineKeyboardButton("صوت", callback_data="sticker_type_voice")
        ],
        [
            InlineKeyboardButton("ستيكر", callback_data="sticker_type_sticker"),
            InlineKeyboardButton("GIF", callback_data="sticker_type_gif")
        ],
        [InlineKeyboardButton("إلغاء الأمر", callback_data="cancel_command")]
    ]
    
    await update.message.reply_text(
        "🎚️ اختر نوع الرد الذي تريد إضافته للستيكر:",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )
    return WAITING_STICKER_TYPE

async def get_sticker_response_type(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    
    type_map = {
        "sticker_type_text": "رسالة",
        "sticker_type_photo": "صورة",
        "sticker_type_video": "فيديو",
        "sticker_type_voice": "صوت",
        "sticker_type_sticker": "ستيكر",
        "sticker_type_gif": "gif"
    }
    
    if query.data == "cancel_command":
        await query.edit_message_text("🚫 تم إلغاء الأمر!")
        return ConversationHandler.END
    
    context.user_data['sticker_response_type'] = type_map[query.data]
    
    keyboard = [
        [InlineKeyboardButton("إلغاء الأمر", callback_data="cancel_command")]
    ]
    
    await query.edit_message_text(
        f"حاضر، الحين أرسلي {type_map[query.data]} عشان أستخدمه كرد:",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )
    return WAITING_STICKER_CONTENT

async def get_sticker_response_content(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    sticker_id = context.user_data['sticker_id']
    response_type = context.user_data['sticker_response_type']
    content = None
    
    try:
        if response_type == 'رسالة':
            content = update.message.text
        elif response_type == 'صورة':
            if update.message.photo:
                content = update.message.photo[-1].file_id
            elif update.message.document and 'image' in update.message.document.mime_type:
                content = update.message.document.file_id
            else:
                raise ValueError("أرسل صورة صالحة")
        elif response_type == 'فيديو':
            if update.message.video:
                content = update.message.video.file_id
            elif update.message.document and 'video' in update.message.document.mime_type:
                content = update.message.document.file_id
            else:
                raise ValueError("أرسل فيديو صالح")
        elif response_type == 'صوت':
            if update.message.voice:
                content = update.message.voice.file_id
            elif update.message.audio:
                content = update.message.audio.file_id
            else:
                raise ValueError("أرسل ملف صوتي صالح")
        elif response_type == 'ستيكر':
            if update.message.sticker:
                content = update.message.sticker.file_id
            else:
                raise ValueError("أرسل ستيكر صالح")
        elif response_type == 'gif':
            if update.message.animation:
                content = update.message.animation.file_id
            elif update.message.document and update.message.document.mime_type == 'video/mp4':
                content = update.message.document.file_id
            else:
                raise ValueError("أرسل ملف GIF صالح")
        
        if not content:
            raise ValueError("المحتوى غير صحيح")
        
        sticker_responses = load_data(DATA_FILES['sticker_responses'])
        sticker_responses[sticker_id] = {
            'type': response_type,
            'content': content,
            'created_at': datetime.now().isoformat(),
            'created_by': update.effective_user.id
        }
        
        if save_data(sticker_responses, DATA_FILES['sticker_responses']):
            await update.message.reply_text("✅ تم حفظ رد الستيكر بنجاح!")
        else:
            await update.message.reply_text("⚠️ يا مالطيف! مشكلة بحفظ الرد!")
        
    except Exception as e:
        logger.error(f"مشكلة بحفظ رد الستيكر: {e}")
        await update.message.reply_text(f"⚠️ يا هبل! {str(e)}")
    
    return ConversationHandler.END

async def list_sticker_responses(update: Update, context: ContextTypes.DEFAULT_TYPE):
    sticker_responses = load_data(DATA_FILES['sticker_responses'])
    if not sticker_responses:
        await update.message.reply_text("⚠️ ماكو ردود للستيكرات!")
        return
    
    message = "🖼️ قائمة ردود الستيكرات:\n\n"
    for i, (sticker_id, response) in enumerate(sticker_responses.items(), 1):
        message += f"{i}. ستيكر ({response['type']})\n"
    
    keyboard = [
        [InlineKeyboardButton("إغلاق القائمة", callback_data="close_list")]
    ]
    
    await update.message.reply_text(
        message,
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

async def delete_sticker_response(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        await update.message.reply_text("🚫 هذا الأمر للمشرفين فقط!")
        return
    
    if not update.message.reply_to_message or not update.message.reply_to_message.sticker:
        sticker_responses = load_data(DATA_FILES['sticker_responses'])
        if not sticker_responses:
            await update.message.reply_text("⚠️ ماكو ردود للستيكرات!")
            return
        
        keyboard = []
        for sticker_id in list(sticker_responses.keys())[:50]:
            keyboard.append([InlineKeyboardButton(
                f"حذف: {sticker_id[:10]}...",
                callback_data=f"delete_sticker_res_{sticker_id}"
            )])
        
        keyboard.append([InlineKeyboardButton("إغلاق القائمة", callback_data="close_list")])
        
        await update.message.reply_text(
            "📋 اختر رد الستيكر الذي تريد حذفه:",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
        return
    
    sticker_id = update.message.reply_to_message.sticker.file_id
    sticker_responses = load_data(DATA_FILES['sticker_responses'])
    if sticker_id in sticker_responses:
        del sticker_responses[sticker_id]
        if save_data(sticker_responses, DATA_FILES['sticker_responses']):
            await update.message.reply_text("✅ تم حذف رد الستيكر!")
        else:
            await update.message.reply_text("⚠️ يا مالطيف! مشكلة بالحذف!")
    else:
        await update.message.reply_text("⚠️ هذا الستيكر ماكو له رد!")

async def delete_sticker_response_button(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    if query.data.startswith('delete_sticker_res_'):
        sticker_id = query.data[19:]
        sticker_responses = load_data(DATA_FILES['sticker_responses'])
        if sticker_id in sticker_responses:
            del sticker_responses[sticker_id]
            if save_data(sticker_responses, DATA_FILES['sticker_responses']):
                await query.edit_message_text("✅ تم حذف رد الستيكر!")
            else:
                await query.edit_message_text("⚠️ يا مالطيف! مشكلة بالحذف!")
        else:
            await query.edit_message_text("⚠️ هذا الستيكر ماكو له رد!")
    elif query.data == "close_list":
        await query.delete_message()
    
    return ConversationHandler.END

async def handle_sticker_response(update: Update, context: ContextTypes.DEFAULT_TYPE):
    sticker_responses = load_data(DATA_FILES['sticker_responses'])
    sticker_id = update.message.sticker.file_id
    
    if sticker_id in sticker_responses:
        response = sticker_responses[sticker_id]
        try:
            if response['type'] == 'رسالة':
                await update.message.reply_text(response['content'])
            elif response['type'] == 'صورة':
                await update.message.reply_photo(response['content'])
            elif response['type'] == 'فيديو':
                await update.message.reply_video(response['content'])
            elif response['type'] == 'صوت':
                await update.message.reply_voice(response['content'])
            elif response['type'] == 'ستيكر':
                await update.message.reply_sticker(response['content'])
            elif response['type'] == 'gif':
                await update.message.reply_animation(response['content'])
        except Exception as e:
            logger.error(f"خطأ بإرسال رد الستيكر: {e}")

# -------------------- نظام الميزات --------------------
class FeatureManager:
    @staticmethod
    def load_features():
        """تحميل إعدادات الميزات من الملف"""
        return load_data(DATA_FILES['features'], {
            "music": True,
            "stickers": True,
            "responses": True,
            "memes": True
        })
    
    @staticmethod
    def save_features(features):
        """حفظ إعدادات الميزات"""
        return save_data(features, DATA_FILES['features'])
    
    @staticmethod
    def is_feature_enabled(feature_name):
        """التحقق من تفعيل الميزة"""
        features = FeatureManager.load_features()
        return features.get(feature_name, False)
    
    @staticmethod
    def toggle_feature(feature_name, enable):
        """تفعيل/تعطيل الميزة"""
        features = FeatureManager.load_features()
        features[feature_name] = enable
        return FeatureManager.save_features(features)

async def list_features(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """عرض حالة الميزات"""
    if not is_admin(update.effective_user.id):
        await update.message.reply_text("🚫 هذا الأمر للمشرفين فقط!")
        return
    
    features = FeatureManager.load_features()
    message = "⚙️ حالة الميزات:\n\n"
    
    for feature, status in features.items():
        message += f"{'✅' if status else '❌'} {feature}\n"
    
    message += "\nاستخدم /togglefeature [اسم الميزة] لتغيير الحالة"
    
    await update.message.reply_text(message)

async def toggle_feature(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """تفعيل/تعطيل الميزات"""
    if not is_admin(update.effective_user.id):
        await update.message.reply_text("🚫 هذا الأمر للمشرفين فقط!")
        return
    
    if not context.args:
        await update.message.reply_text("⚠️ يرجى تحديد اسم الميزة!\nاستخدم /features لرؤية الميزات المتاحة")
        return
    
    feature_name = context.args[0].lower()
    features = FeatureManager.load_features()
    
    if feature_name not in features:
        await update.message.reply_text(f"⚠️ الميزة '{feature_name}' غير موجودة!\nاستخدم /features لرؤية الميزات المتاحة")
        return
    
    new_status = not features[feature_name]
    FeatureManager.toggle_feature(feature_name, new_status)
    
    await update.message.reply_text(f"✅ تم {'تفعيل' if new_status else 'تعطيل'} ميزة '{feature_name}' بنجاح!")

# -------------------- نظام المشرفين --------------------
async def add_admin(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """إضافة مشرف جديد"""
    if not is_admin(update.effective_user.id):
        await update.message.reply_text("🚫 هذا الأمر للمشرفين فقط!")
        return ConversationHandler.END
    
    if context.args:
        admin_id = context.args[0]
        if admin_id in data['admins'].get("admins", []):
            await update.message.reply_text("⚠️ هذا المستخدم مشرف بالفعل!")
            return ConversationHandler.END
        
        data['admins']["admins"].append(admin_id)
        save_data(data['admins'], DATA_FILES['admins'])
        await update.message.reply_text(f"✅ تمت إضافة المشرف {admin_id} بنجاح!")
        return ConversationHandler.END
    
    keyboard = [
        [InlineKeyboardButton("إلغاء الأمر", callback_data="cancel_command")]
    ]
    
    await update.message.reply_text(
        "🆔 أرسل لي معرف المستخدم الذي تريد إضافته كمشرف:",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )
    return WAITING_ADMIN_ID

async def handle_admin_id(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """معالجة معرف المشرف الجديد"""
    admin_id = update.message.text
    
    if admin_id in data['admins'].get("admins", []):
        await update.message.reply_text("⚠️ هذا المستخدم مشرف بالفعل!")
        return ConversationHandler.END
    
    data['admins']["admins"].append(admin_id)
    save_data(data['admins'], DATA_FILES['admins'])
    await update.message.reply_text(f"✅ تمت إضافة المشرف {admin_id} بنجاح!")
    return ConversationHandler.END

async def add_admin_button(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """إضافة مشرف عبر الزر"""
    query = update.callback_query
    await query.answer()
    
    admin_id = query.data.split('_')[-1]
    if admin_id in data['admins'].get("admins", []):
        await query.edit_message_text("⚠️ هذا المستخدم مشرف بالفعل!")
        return
    
    data['admins']["admins"].append(admin_id)
    save_data(data['admins'], DATA_FILES['admins'])
    await query.edit_message_text(f"✅ تمت إضافة المشرف {admin_id} بنجاح!")

# -------------------- الوظائف المساعدة --------------------
def load_data(filename, default=None):
    if default is None:
        default = {}
    try:
        if os.path.exists(filename):
            with open(filename, 'r', encoding='utf-8') as f:
                return json.load(f)
    except Exception as e:
        logger.error(f"خطأ بقراءة الملف {filename}: {e}")
    return default

def save_data(data, filename):
    try:
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=4)
        return True
    except Exception as e:
        logger.error(f"خطأ بحفظ الملف {filename}: {e}")
        return False

async def send_typing_action(update: Update):
    try:
        await update.effective_chat.send_action(action="typing")
    except Exception as e:
        logger.error(f"خطأ بمؤشر الكتابة: {e}")

def is_admin(user_id):
    return str(user_id) in data['admins'].get("admins", [])

def register_user(user_id, username):
    user_id = str(user_id)
    data['users'][user_id] = {
        "username": username,
        "first_seen": datetime.now().isoformat(),
        "last_seen": datetime.now().isoformat(),
        "usage_count": data['users'].get(user_id, {}).get("usage_count", 0) + 1
    }
    save_data(data['users'], DATA_FILES['users'])

def add_music_history(query, result):
    if 'history' not in data['music_history']:
        data['music_history']['history'] = []
    data['music_history']['history'].append({
        "query": query,
        "result": result,
        "date": datetime.now().isoformat()
    })
    save_data(data['music_history'], DATA_FILES['music_history'])

# -------------------- معالجات الأوامر --------------------
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await send_typing_action(update)
    user = update.effective_user
    register_user(user.id, user.username)
    
    welcome_msg = f"""
🕌 هلا والله {user.mention_markdown()}!
أنا بوت عراقي متكامل لكل شي!

📌 أوامر البوت:
▫️ /start - شوف الرسالة الترحيبية
▫️ /addresponse - أضف رد جديد (نص/صورة/فيديو/صوت/ستيكر/GIF)
▫️ /addstickerresponse - أضف رد على ستيكر
▫️ /listresponses - شوف كل الردود
▫️ /liststickerresponses - شوف ردود الستيكرات
▫️ /delresponse [النص] - احذف رد
▫️ /delstickerresponse - احذف رد ستيكر (بالرد على الستيكر)
▫️ /stats - شوف إحصائيات البوت
▫️ /addadmin [ايدي] - أضف مشرف جديد (للمشرفين فقط)
▫️ /togglefeature [اسم الميزة] - تفعيل/تعطيل الميزات (للمشرفين)
▫️ /features - عرض حالة الميزات

🎵 لتحميل أغنية:
اكتب "نوط موسيقى" أو "نوطي" وبعدين اسم الأغنية
مثال: "نوط موسيقى عدنان إبراهيم" أو "نوطي عدنان إبراهيم"

🎭 لتحميل ميمز:
اكتب "ميمز+" وبعدين اسم الميم
مثال: "ميمز+ قطط مضحكة"

🎥 لتحميل فيديو:
نفس الأمر واختار "فيديو"

📜 للحصول على كلمات الأغنية:
اضغط على زر "كلمات" بعد البحث

🖼️ لتحويل صورة/فيديو إلى ستيكر:
اكتب "نوط صنع" وأرسل الصورة/الفيديو

⚡ مميزات جديدة:
- تحميل سريع ومضمون
- دعم كلمات الأغاني
- تحويل المحتوى إلى ستيكرات مباشرة
- إضافة الستيكرات إلى حزمك الخاصة
- جودة عالية بدون مشاكل
- نظام ميمز متكامل
- نظام ردود متكامل
"""
    await update.message.reply_markdown(welcome_msg)

async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    await update.message.reply_text("🚫 تم إلغاء الأمر!")
    return ConversationHandler.END

# -------------------- نظام نوطي الموسيقي المحسن --------------------
async def handle_nooty_request(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """معالجة طلبات نوطي الموسيقية"""
    if not FeatureManager.is_feature_enabled("music"):
        return
    
    query = update.message.text.replace("نوطي", "").strip()
    if not query:
        await update.message.reply_text("📛 اكتب اسم الأغنية بعد 'نوطي'!")
        return
    
    msg = await update.message.reply_text(f"🔍 عم أدور على '{query}'...")
    
    try:
        songs = await EnhancedMusicSystem.search_song(query)
        if not songs:
            await msg.edit_text("❌ ما حصلت شي! جرب أغنية ثانية")
            return
        
        if len(songs) == 1:
            song = songs[0]
            await show_song_options(update, context, song, msg)
            return
        
        keyboard = []
        for i, song in enumerate(songs[:5], 1):
            keyboard.append([
                InlineKeyboardButton(
                    f"{i}. {song['title'][:30]}...",
                    callback_data=f"song_{i-1}"
                )
            ])
        
        context.user_data['search_results'] = songs[:5]
        
        await msg.edit_text(
            "🎵 وجدت عدة نتائج، اختر الأغنية التي تريدها:",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
        
    except Exception as e:
        logger.error(f"خطأ بطلب الموسيقى: {e}")
        await msg.edit_text("🔥 والله صار خطأ! جرب مرة ثانية")

async def show_song_options(update: Update, context: ContextTypes.DEFAULT_TYPE, song: dict, msg=None):
    if not msg:
        msg = await update.message.reply_text(f"🎵 وجدت: {song['title']}")
    
    keyboard = [
        [
            InlineKeyboardButton("🎵 حمل صوت", callback_data=f"audio_{song['url']}"),
            InlineKeyboardButton("🎬 حمل فيديو", callback_data=f"video_{song['url']}")
        ],
        [
            InlineKeyboardButton("🔗 رابط يوتيوب", url=song['url']),
            InlineKeyboardButton("🎶 رابط سبوتيفاي", url=song['spotify_url'])
        ]
    ]
    
    lyrics = await EnhancedMusicSystem.get_lyrics(song['title'])
    if lyrics:
        keyboard.append([InlineKeyboardButton("📜 كلمات الأغنية", callback_data=f"lyrics_{song['title']}")])
    
    await msg.edit_text(
        f"🎶 {song['title']}\n\n"
        "أختر طريقة التحميل:",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

async def handle_song_selection(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    if query.data.startswith('song_'):
        song_index = int(query.data.split('_')[1])
        songs = context.user_data.get('search_results', [])
        
        if song_index < len(songs):
            song = songs[song_index]
            await show_song_options(update, context, song, query.message)
        else:
            await query.edit_message_text("⚠️ الاختيار غير صالح!")
        
        return
    
    if query.data.startswith('lyrics_'):
        song_query = query.data[7:]
        lyrics = await EnhancedMusicSystem.get_lyrics(song_query)
        
        if lyrics:
            if len(lyrics) > 4000:
                for part in [lyrics[i:i+4000] for i in range(0, len(lyrics), 4000)]:
                    await query.message.reply_text(f"📜 كلمات الأغنية:\n\n{part}")
            else:
                await query.message.reply_text(f"📜 كلمات الأغنية:\n\n{lyrics}")
        else:
            await query.message.reply_text("⚠️ لم أتمكن من العثور على كلمات هذه الأغنية")
        
        return
    
    choice, url = query.data.split('_', 1)
    await query.edit_message_text("⏳ عم أحمل... اصبر شوي")
    
    try:
        if choice == 'audio':
            file_path, title = await EnhancedMusicSystem.download_audio(url)
            if file_path:
                try:
                    await context.bot.send_audio(
                        chat_id=query.message.chat_id,
                        audio=InputFile(file_path),
                        title=title,
                        performer="البوت العراقي",
                        duration=120,
                        reply_to_message_id=query.message.message_id
                    )
                    add_music_history(url, "صوت")
                except Exception as e:
                    logger.error(f"خطأ بإرسال الصوت: {e}")
                    await query.edit_message_text("💢 مشكلة بإرسال الصوت!")
                finally:
                    if os.path.exists(file_path):
                        os.remove(file_path)
            else:
                await query.edit_message_text("💢 ما قدرت أحمل الصوت!")
        
        elif choice == 'video':
            file_path, title = await EnhancedMusicSystem.download_video(url)
            if file_path:
                try:
                    await context.bot.send_video(
                        chat_id=query.message.chat_id,
                        video=InputFile(file_path),
                        caption=title,
                        duration=120,
                        supports_streaming=True,
                        reply_to_message_id=query.message.message_id
                    )
                    add_music_history(url, "فيديو")
                except Exception as e:
                    logger.error(f"خطأ بإرسال الفيديو: {e}")
                    await query.edit_message_text("💢 مشكلة بإرسال الفيديو!")
                finally:
                    if os.path.exists(file_path):
                        os.remove(file_path)
            else:
                await query.edit_message_text("💢 ما قدرت أحمل الفيديو!")
    except Exception as e:
        logger.error(f"خطأ بمعالجة التحميل: {e}")
        await query.edit_message_text(f"💥 والله صار خطأ بالتحميل!\n\n{str(e)}")

# -------------------- نظام الميمز المحسن --------------------
async def handle_meme_request(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """معالجة طلبات الميمز"""
    if not FeatureManager.is_feature_enabled("memes"):
        return
    
    query = update.message.text.replace("ميمز+", "").strip()
    if not query:
        await update.message.reply_text("📛 اكتب اسم الميم بعد 'ميمز+'!")
        return
    
    msg = await update.message.reply_text(f"🔍 عم أدور على ميمز '{query}'...")
    
    try:
        meme = await MemeSystem.search_meme(query)
        if not meme:
            await msg.edit_text("❌ ما حصلت شي! جرب كلمة ثانية")
            return
        
        keyboard = [
            [
                InlineKeyboardButton("🎬 حمل الفيديو", callback_data=f"video_{meme['url']}"),
                InlineKeyboardButton("🔗 رابط يوتيوب", url=meme['url'])
            ]
        ]
        
        await msg.edit_text(
            f"🎭 حصلت: {meme['title']}\n\n"
            "أختر طريقة التحميل:",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
    except Exception as e:
        logger.error(f"خطأ بطلب الميمز: {e}")
        await msg.edit_text("🔥 والله صار خطأ! جرب مرة ثانية")

async def handle_meme_choice(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """معالجة اختيار تحميل الميم"""
    query = update.callback_query
    await query.answer()
    
    if query.data.startswith('video_'):
        url = query.data[6:]
        await query.edit_message_text("⏳ عم أحمل الميم... اصبر شوي")
        
        try:
            file_path, title = await EnhancedMusicSystem.download_video(url)
            if file_path:
                try:
                    await context.bot.send_video(
                        chat_id=query.message.chat_id,
                        video=InputFile(file_path),
                        caption=title,
                        duration=120,
                        supports_streaming=True,
                        reply_to_message_id=query.message.message_id
                    )
                    add_music_history(url, "ميم")
                except Exception as e:
                    logger.error(f"خطأ بإرسال الفيديو: {e}")
                    await query.edit_message_text("💢 مشكلة بإرسال الفيديو!")
                finally:
                    if os.path.exists(file_path):
                        os.remove(file_path)
            else:
                await query.edit_message_text("💢 ما قدرت أحمل الفيديو!")
        except Exception as e:
            logger.error(f"خطأ بمعالجة التحميل: {e}")
            await query.edit_message_text(f"💥 والله صار خطأ بالتحميل!\n\n{str(e)}")

# -------------------- نظام تحويل المحتوى إلى ستيكر المحسن --------------------
async def start_sticker_creation(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """بدء عملية إنشاء ستيكر"""
    if not FeatureManager.is_feature_enabled("stickers"):
        await update.message.reply_text("🚫 ميزة الستيكرات معطلة حالياً!")
        return ConversationHandler.END
    
    keyboard = [
        [InlineKeyboardButton("إلغاء الأمر", callback_data="cancel_command")]
    ]
    
    await update.message.reply_text(
        "🎨 أرسل لي الصورة أو الفيديو أو GIF الذي تريد تحويله إلى ستيكر:\n\n"
        "ملاحظات:\n"
        "- للصور: سيتم تحويلها إلى ستيكر ثابت\n"
        "- للفيديوهات/GIF: سيتم تحويلها إلى ستيكر متحرك\n"
        "- يمكن أن تصل مدة الفيديو إلى 5 ثواني",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )
    return WAITING_STICKER_CREATION

async def handle_sticker_creation(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """معالجة المحتوى المرسل لتحويله إلى ستيكر"""
    try:
        file_path = None
        is_video = False
        
        if update.message.photo:
            # معالجة الصور
            photo = update.message.photo[-1]
            file = await context.bot.get_file(photo.file_id)
            file_path = f"downloads/{datetime.now().timestamp()}_photo.jpg"
            await file.download_to_drive(file_path)
            
        elif update.message.video or update.message.document and update.message.document.mime_type.startswith('video/'):
            # معالجة الفيديوهات
            is_video = True
            video_file = await context.bot.get_file(update.message.video or update.message.document)
            file_path = f"downloads/{datetime.now().timestamp()}_video.mp4"
            await video_file.download_to_drive(file_path)
            
        elif update.message.animation:
            # معالجة GIF
            is_video = True
            gif_file = await context.bot.get_file(update.message.animation.file_id)
            file_path = f"downloads/{datetime.now().timestamp()}_animation.mp4"
            await gif_file.download_to_drive(file_path)
            
        else:
            await update.message.reply_text("⚠️ يرجى إرسال صورة أو فيديو أو GIF فقط!")
            return WAITING_STICKER_CREATION
        
        # بدء عملية التحويل
        await StickerConverter.convert_to_sticker(update, context, file_path, is_video)
        
    except Exception as e:
        logger.error(f"خطأ بمعالجة المحتوى: {e}")
        await update.message.reply_text("💥 حدث خطأ أثناء معالجة المحتوى!")
    
    return WAITING_STICKER_PACK

# -------------------- نظام الإحصائيات المحسن --------------------
async def stats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """عرض إحصائيات البوت"""
    stats_text = f"""
📊 إحصائيات البوت:

• عدد الردود النصية: {len(ResponseSystem.load_responses())}
• عدد ردود الستيكرات: {len(load_data(DATA_FILES['sticker_responses']))}
• عدد المستخدمين: {len(data['users'])}
• طلبات الموسيقى: {len(data['music_history'].get('history', []))}
• أكثر الردود استخداماً: {max(ResponseSystem.load_response_stats().items(), key=lambda x: x[1], default=('لا يوجد', 0))[0]}
• آخر تحديث: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
"""
    keyboard = [
        [InlineKeyboardButton("إغلاق", callback_data="close_stats")]
    ]
    
    await update.message.reply_text(
        stats_text,
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

async def close_stats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """إغلاق نافذة الإحصائيات"""
    query = update.callback_query
    await query.answer()
    await query.delete_message()

# -------------------- معالجة الرسائل --------------------
async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """معالجة جميع الرسائل الواردة"""
    try:
        if update.edited_message:
            return
        
        user = update.effective_user
        register_user(user.id, user.username)
        
        # معالجة طلبات الموسيقى
        if update.message.text and ("نوط موسيقى" in update.message.text.lower() or update.message.text.startswith("نوطي")):
            return await handle_nooty_request(update, context)
        
        # معالجة طلبات الميمز
        if update.message.text and update.message.text.startswith("ميمز+"):
            return await handle_meme_request(update, context)
        
        # معالجة الردود المحفوظة
        if update.message.text and FeatureManager.is_feature_enabled("responses"):
            await ResponseSystem.handle_text_response(update, context)
        
        # معالجة ردود الستيكرات
        elif update.message.sticker and FeatureManager.is_feature_enabled("stickers"):
            await handle_sticker_response(update, context)
    
    except Exception as e:
        logger.error(f"خطأ بمعالجة الرسالة: {e}")

# -------------------- تشغيل البوت --------------------
def main():
    # تحميل البيانات
    global data
    data = {name: load_data(file) for name, file in DATA_FILES.items()}
    
    # إعداد المشرفين الأساسيين إذا لم يكن هناك مشرفين
    if not data['admins'] or 'admins' not in data['admins']:
        data['admins'] = {"admins": DEFAULT_ADMINS}
        save_data(data['admins'], DATA_FILES['admins'])
    
    # إعداد الميزات إذا لم تكن موجودة
    if not data['features']:
        data['features'] = {
            "music": True,
            "stickers": True,
            "responses": True,
            "memes": True
        }
        save_data(data['features'], DATA_FILES['features'])
    
    # إنشاء البوت
    app = Application.builder().token(TOKEN).build()
    
    # إضافة معالجات المحادثة
    response_conv_handler = ConversationHandler(
        entry_points=[CommandHandler('addresponse', ResponseSystem.add_response)],
        states={
            WAITING_RESPONSE: [MessageHandler(filters.TEXT & ~filters.COMMAND, ResponseSystem.get_response_text)],
            WAITING_TYPE: [CallbackQueryHandler(ResponseSystem.get_response_type)],
            WAITING_CONTENT: [
                MessageHandler(
                    filters.TEXT | filters.PHOTO | filters.VIDEO | 
                    filters.VOICE | filters.Sticker.ALL | filters.ANIMATION |
                    filters.Document.ALL | filters.LOCATION,
                    ResponseSystem.get_response_content
                )
            ],
            WAITING_RESPONSE_CONDITION: [CallbackQueryHandler(ResponseSystem.get_response_condition)],
            WAITING_RESPONSE_TIME: [MessageHandler(filters.TEXT & ~filters.COMMAND, ResponseSystem.get_response_time_condition)],
            WAITING_RESPONSE_LIMIT: [MessageHandler(filters.TEXT & ~filters.COMMAND, ResponseSystem.get_response_limit_condition)],
            WAITING_RESPONSE_GROUP: [MessageHandler(filters.TEXT & ~filters.COMMAND, ResponseSystem.get_response_group_condition)],
        },
        fallbacks=[CommandHandler('cancel', cancel), CallbackQueryHandler(cancel, pattern="^cancel_command$")],
        per_message=False
    )
    
    sticker_conv_handler = ConversationHandler(
        entry_points=[CommandHandler('addstickerresponse', add_sticker_response)],
        states={
            WAITING_STICKER_RESPONSE: [MessageHandler(filters.Sticker.ALL, get_sticker_for_response)],
            WAITING_STICKER_TYPE: [CallbackQueryHandler(get_sticker_response_type)],
            WAITING_STICKER_CONTENT: [
                MessageHandler(
                    filters.TEXT | filters.PHOTO | filters.VIDEO | 
                    filters.VOICE | filters.Sticker.ALL | filters.ANIMATION,
                    get_sticker_response_content
                )
            ],
        },
        fallbacks=[CommandHandler('cancel', cancel), CallbackQueryHandler(cancel, pattern="^cancel_command$")],
        per_message=False
    )
    
    sticker_creation_handler = ConversationHandler(
        entry_points=[MessageHandler(filters.Regex(r'^نوط صنع$'), start_sticker_creation)],
        states={
            WAITING_STICKER_CREATION: [
                MessageHandler(
                    filters.PHOTO | filters.VIDEO | filters.Document.VIDEO | filters.ANIMATION,
                    handle_sticker_creation
                )
            ],
            WAITING_STICKER_PACK: [
                MessageHandler(filters.Sticker.ALL, StickerConverter.handle_sticker_pack),
                CallbackQueryHandler(StickerConverter.cancel_sticker, pattern="^cancel_sticker$")
            ],
            WAITING_STICKER_EMOJI: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, StickerConverter.handle_sticker_emoji)
            ],
        },
        fallbacks=[CommandHandler('cancel', cancel), CallbackQueryHandler(cancel, pattern="^cancel_command$")],
        per_message=False
    )
    
    admin_conv_handler = ConversationHandler(
        entry_points=[CommandHandler('addadmin', add_admin)],
        states={
            WAITING_ADMIN_ID: [MessageHandler(filters.TEXT & ~filters.COMMAND, handle_admin_id)],
        },
        fallbacks=[CommandHandler('cancel', cancel), CallbackQueryHandler(cancel, pattern="^cancel_command$")],
        per_message=False
    )
    
    # إضافة جميع المعالجات
    app.add_handler(response_conv_handler)
    app.add_handler(sticker_conv_handler)
    app.add_handler(sticker_creation_handler)
    app.add_handler(admin_conv_handler)
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("listresponses", ResponseSystem.list_responses))
    app.add_handler(CommandHandler("liststickerresponses", list_sticker_responses))
    app.add_handler(CommandHandler("delresponse", ResponseSystem.delete_response))
    app.add_handler(CommandHandler("delstickerresponse", delete_sticker_response))
    app.add_handler(CommandHandler("stats", stats))
    app.add_handler(CommandHandler("features", list_features))
    app.add_handler(CommandHandler("togglefeature", toggle_feature))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    app.add_handler(MessageHandler(filters.Sticker.ALL, handle_message))
    app.add_handler(CallbackQueryHandler(handle_song_selection, pattern="^song_"))
    app.add_handler(CallbackQueryHandler(handle_song_selection))
    app.add_handler(CallbackQueryHandler(handle_meme_choice, pattern="^video_"))
    app.add_handler(CallbackQueryHandler(ResponseSystem.delete_response_button, pattern="^delete_res_"))
    app.add_handler(CallbackQueryHandler(delete_sticker_response_button, pattern="^delete_sticker_res_"))
    app.add_handler(CallbackQueryHandler(add_admin_button, pattern="^add_admin_"))
    app.add_handler(CallbackQueryHandler(close_stats, pattern="^close_stats$"))
    app.add_handler(CallbackQueryHandler(StickerConverter.add_to_pack, pattern="^add_to_pack$"))
    app.add_handler(CallbackQueryHandler(StickerConverter.cancel_sticker, pattern="^cancel_sticker$"))
    
    # تشغيل البوت
    app.run_polling()
    logger.info("✅ البوت العراقي شغال!")

if __name__ == '__main__':
    # إنشاء ملفات البيانات إذا ما موجودة
    for file in DATA_FILES.values():
        if not os.path.exists(file):
            if file == 'music_history.json':
                save_data({"history": []}, file)
            elif file == 'features.json':
                save_data({
                    "music": True,
                    "stickers": True,
                    "responses": True,
                    "memes": True
                }, file)
            elif file == 'response_stats.json':
                save_data({}, file)
            else:
                save_data({}, file)
    
    # إنشاء مجلد التحميلات إذا ما موجود
    if not os.path.exists('downloads'):
        os.makedirs('downloads')
    
    main()
