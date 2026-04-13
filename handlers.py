import logging
from aiogram import Router, F, Bot
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, CallbackQuery

import database as db
from config import ADMIN_ID
from keyboards import (
    main_menu_keyboard,
    cancel_keyboard,
    skip_cancel_keyboard,
    confirm_order_keyboard,
    admin_order_keyboard,
    admin_panel_keyboard,
    status_label,
)
from states import OrderForm, AdminComment

logger = logging.getLogger(__name__)
router = Router()


def order_summary(order_data: dict, order_id: int | None = None) -> str:
    lines = []
    if order_id:
        lines.append(f"📌 <b>Заявка #{order_id}</b>")
    lines.append(f"👗 <b>Что сшить:</b> {order_data.get('item', '—')}")
    lines.append(f"🧵 <b>Ткань/материал:</b> {order_data.get('fabric', '—')}")
    lines.append(f"📐 <b>Размеры:</b> {order_data.get('sizes', '—')}")
    lines.append(f"📅 <b>Срок:</b> {order_data.get('deadline', '—')}")
    lines.append(f"💰 <b>Бюджет:</b> {order_data.get('budget', '—')}")
    if order_id:
        lines.append(f"📊 <b>Статус:</b> {status_label(order_data.get('status', 'new'))}")
    if order_data.get("admin_comment"):
        lines.append(f"💬 <b>Комментарий:</b> {order_data['admin_comment']}")
    return "\n".join(lines)


@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext) -> None:
    await state.clear()
    await db.upsert_user(
        message.from_user.id,
        message.from_user.username,
        message.from_user.full_name,
    )
    await message.answer(
        "👗 <b>Добро пожаловать в швейный цех!</b>\n\n"
        "Здесь вы можете оставить заявку на пошив изделия. "
        "Мы свяжемся с вами после рассмотрения заявки.\n\n"
        "Выберите действие:",
        reply_markup=main_menu_keyboard(),
        parse_mode="HTML",
    )


@router.message(Command("help"))
async def cmd_help(message: Message) -> None:
    await message.answer(
        "ℹ️ <b>Помощь</b>\n\n"
        "📝 <b>Оставить заявку</b> — создать новый заказ на пошив\n"
        "📦 <b>Мои заказы</b> — просмотр статуса ваших заявок\n\n"
        "При оформлении заявки вас попросят:\n"
        "1. Описать изделие\n"
        "2. Прикрепить фото или эскиз (необязательно)\n"
        "3. Указать ткань/материал\n"
        "4. Указать размеры\n"
        "5. Указать желаемый срок\n"
        "6. Указать бюджет\n\n"
        "После подачи заявки администратор её рассмотрит и ответит вам.",
        parse_mode="HTML",
        reply_markup=main_menu_keyboard(),
    )


@router.message(Command("admin"))
async def cmd_admin(message: Message) -> None:
    if message.from_user.id != ADMIN_ID:
        await message.answer("⛔ У вас нет доступа к этой команде.")
        return
    await message.answer(
        "🔧 <b>Админ-панель</b>\n\nВыберите раздел:",
        parse_mode="HTML",
        reply_markup=admin_panel_keyboard(),
    )


@router.message(F.text == "📝 Оставить заявку")
async def start_order(message: Message, state: FSMContext) -> None:
    await state.set_state(OrderForm.item)
    await message.answer(
        "📝 <b>Шаг 1/6 — Что сшить?</b>\n\n"
        "Опишите изделие, которое хотите заказать.\n"
        "Например: <i>Платье в пол, вечернее, с открытой спиной</i>",
        parse_mode="HTML",
        reply_markup=cancel_keyboard(),
    )


@router.message(F.text == "📦 Мои заказы")
async def my_orders(message: Message) -> None:
    orders = await db.get_user_orders(message.from_user.id)
    if not orders:
        await message.answer(
            "У вас пока нет заявок.\nНажмите <b>«📝 Оставить заявку»</b>, чтобы создать первую.",
            parse_mode="HTML",
            reply_markup=main_menu_keyboard(),
        )
        return

    await message.answer(f"📦 <b>Ваши заявки ({len(orders)} шт.):</b>", parse_mode="HTML")
    for order in orders:
        text = order_summary(order, order["id"])
        if order.get("photo_file_id"):
            await message.answer_photo(
                photo=order["photo_file_id"],
                caption=text,
                parse_mode="HTML",
            )
        else:
            await message.answer(text, parse_mode="HTML")


@router.message(F.text == "❌ Отмена")
async def cancel_order(message: Message, state: FSMContext) -> None:
    await state.clear()
    await message.answer(
        "❌ Оформление заявки отменено.",
        reply_markup=main_menu_keyboard(),
    )


@router.message(OrderForm.item)
async def process_item(message: Message, state: FSMContext) -> None:
    if not message.text or len(message.text.strip()) < 3:
        await message.answer("Пожалуйста, опишите изделие подробнее (минимум 3 символа).")
        return
    await state.update_data(item=message.text.strip())
    await state.set_state(OrderForm.photo)
    await message.answer(
        "📷 <b>Шаг 2/6 — Фото или эскиз</b>\n\n"
        "Прикрепите фото или эскиз изделия (необязательно).\n"
        "Нажмите <b>«⏭ Пропустить»</b>, если фото нет.",
        parse_mode="HTML",
        reply_markup=skip_cancel_keyboard(),
    )


@router.message(OrderForm.photo, F.photo)
async def process_photo(message: Message, state: FSMContext) -> None:
    photo_file_id = message.photo[-1].file_id
    await state.update_data(photo_file_id=photo_file_id)
    await state.set_state(OrderForm.fabric)
    await message.answer(
        "🧵 <b>Шаг 3/6 — Ткань и материал</b>\n\n"
        "Укажите предпочтительную ткань или материал.\n"
        "Например: <i>Шёлк, хлопок, джинс, не знаю — на ваше усмотрение</i>",
        parse_mode="HTML",
        reply_markup=cancel_keyboard(),
    )


@router.message(OrderForm.photo, F.text == "⏭ Пропустить")
async def skip_photo(message: Message, state: FSMContext) -> None:
    await state.update_data(photo_file_id=None)
    await state.set_state(OrderForm.fabric)
    await message.answer(
        "🧵 <b>Шаг 3/6 — Ткань и материал</b>\n\n"
        "Укажите предпочтительную ткань или материал.\n"
        "Например: <i>Шёлк, хлопок, джинс, не знаю — на ваше усмотрение</i>",
        parse_mode="HTML",
        reply_markup=cancel_keyboard(),
    )


@router.message(OrderForm.photo)
async def process_photo_wrong(message: Message) -> None:
    await message.answer(
        "Пожалуйста, отправьте фото или нажмите <b>«⏭ Пропустить»</b>.",
        parse_mode="HTML",
    )


@router.message(OrderForm.fabric)
async def process_fabric(message: Message, state: FSMContext) -> None:
    if not message.text or len(message.text.strip()) < 2:
        await message.answer("Пожалуйста, укажите ткань или материал.")
        return
    await state.update_data(fabric=message.text.strip())
    await state.set_state(OrderForm.sizes)
    await message.answer(
        "📐 <b>Шаг 4/6 — Размеры</b>\n\n"
        "Укажите ваши мерки или размер одежды.\n"
        "Например: <i>Рост 165, ОГ 88, ОТ 68, ОБ 94</i> или <i>Размер 42 (S)</i>",
        parse_mode="HTML",
        reply_markup=cancel_keyboard(),
    )


@router.message(OrderForm.sizes)
async def process_sizes(message: Message, state: FSMContext) -> None:
    if not message.text or len(message.text.strip()) < 2:
        await message.answer("Пожалуйста, укажите размеры.")
        return
    await state.update_data(sizes=message.text.strip())
    await state.set_state(OrderForm.deadline)
    await message.answer(
        "📅 <b>Шаг 5/6 — Желаемый срок</b>\n\n"
        "Когда вам нужно готовое изделие?\n"
        "Например: <i>К 1 июня 2025, через 2 недели, не срочно</i>",
        parse_mode="HTML",
        reply_markup=cancel_keyboard(),
    )


@router.message(OrderForm.deadline)
async def process_deadline(message: Message, state: FSMContext) -> None:
    if not message.text or len(message.text.strip()) < 2:
        await message.answer("Пожалуйста, укажите желаемый срок.")
        return
    await state.update_data(deadline=message.text.strip())
    await state.set_state(OrderForm.budget)
    await message.answer(
        "💰 <b>Шаг 6/6 — Бюджет</b>\n\n"
        "Укажите ваш примерный бюджет на пошив.\n"
        "Например: <i>До 5000 руб., 3000–7000 руб., обсудим при встрече</i>",
        parse_mode="HTML",
        reply_markup=cancel_keyboard(),
    )


@router.message(OrderForm.budget)
async def process_budget(message: Message, state: FSMContext) -> None:
    if not message.text or len(message.text.strip()) < 2:
        await message.answer("Пожалуйста, укажите бюджет.")
        return
    await state.update_data(budget=message.text.strip())
    await state.set_state(OrderForm.confirm)

    data = await state.get_data()
    summary = (
        "✅ <b>Проверьте вашу заявку:</b>\n\n"
        + order_summary(data)
        + "\n\n"
        + ("🖼 <i>Фото прикреплено</i>" if data.get("photo_file_id") else "🖼 <i>Фото не прикреплено</i>")
    )

    if data.get("photo_file_id"):
        await message.answer_photo(
            photo=data["photo_file_id"],
            caption=summary,
            parse_mode="HTML",
            reply_markup=confirm_order_keyboard(),
        )
    else:
        await message.answer(summary, parse_mode="HTML", reply_markup=confirm_order_keyboard())


@router.callback_query(OrderForm.confirm, F.data == "order_submit")
async def submit_order(callback: CallbackQuery, state: FSMContext, bot: Bot) -> None:
    data = await state.get_data()
    await state.clear()

    order_id = await db.create_order(
        user_id=callback.from_user.id,
        item=data["item"],
        photo_file_id=data.get("photo_file_id"),
        fabric=data["fabric"],
        sizes=data["sizes"],
        deadline=data["deadline"],
        budget=data["budget"],
    )

    await callback.message.edit_reply_markup(reply_markup=None)
    await callback.message.answer(
        f"🎉 <b>Заявка #{order_id} успешно отправлена!</b>\n\n"
        "Мы рассмотрим её в ближайшее время и свяжемся с вами.",
        parse_mode="HTML",
        reply_markup=main_menu_keyboard(),
    )

    order = await db.get_order(order_id)
    user = callback.from_user
    admin_text = (
        f"📬 <b>Новая заявка от @{user.username or user.full_name}</b>\n"
        f"👤 ID: <code>{user.id}</code>\n\n"
        + order_summary(order, order_id)
    )

    try:
        if order.get("photo_file_id"):
            await bot.send_photo(
                chat_id=ADMIN_ID,
                photo=order["photo_file_id"],
                caption=admin_text,
                parse_mode="HTML",
                reply_markup=admin_order_keyboard(order_id),
            )
        else:
            await bot.send_message(
                chat_id=ADMIN_ID,
                text=admin_text,
                parse_mode="HTML",
                reply_markup=admin_order_keyboard(order_id),
            )
    except Exception as e:
        logger.error(f"Failed to notify admin about order #{order_id}: {e}")

    await callback.answer()


@router.callback_query(OrderForm.confirm, F.data == "order_restart")
async def restart_order(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await callback.message.edit_reply_markup(reply_markup=None)
    await callback.message.answer(
        "🔄 Заявка сброшена. Начните заново:",
        reply_markup=main_menu_keyboard(),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("admin_list_"))
async def admin_list_orders(callback: CallbackQuery) -> None:
    if callback.from_user.id != ADMIN_ID:
        await callback.answer("⛔ Нет доступа.", show_alert=True)
        return

    filter_map = {
        "admin_list_new": "new",
        "admin_list_accepted": "accepted",
        "admin_list_rejected": "rejected",
        "admin_list_all": None,
    }
    status = filter_map.get(callback.data)
    orders = await db.get_all_orders(status)

    if not orders:
        await callback.answer("Заявок не найдено.", show_alert=True)
        return

    await callback.answer()
    for order in orders:
        user_info = f"👤 User ID: <code>{order['user_id']}</code>"
        text = f"{user_info}\n" + order_summary(order, order["id"])
        kb = admin_order_keyboard(order["id"])
        if order.get("photo_file_id"):
            await callback.message.answer_photo(
                photo=order["photo_file_id"],
                caption=text,
                parse_mode="HTML",
                reply_markup=kb,
            )
        else:
            await callback.message.answer(text, parse_mode="HTML", reply_markup=kb)


@router.callback_query(F.data.startswith("admin_accept_"))
async def admin_accept(callback: CallbackQuery, bot: Bot) -> None:
    if callback.from_user.id != ADMIN_ID:
        await callback.answer("⛔ Нет доступа.", show_alert=True)
        return

    order_id = int(callback.data.split("_")[2])
    await db.update_order_status(order_id, "accepted")

    user_id = await db.get_order_user_id(order_id)
    if user_id:
        try:
            await bot.send_message(
                chat_id=user_id,
                text=f"✅ <b>Ваша заявка #{order_id} принята!</b>\n\nМы свяжемся с вами для уточнения деталей.",
                parse_mode="HTML",
            )
        except Exception as e:
            logger.error(f"Failed to notify user {user_id}: {e}")

    await callback.message.edit_reply_markup(reply_markup=None)
    await callback.answer(f"✅ Заявка #{order_id} принята.", show_alert=True)


@router.callback_query(F.data.startswith("admin_reject_"))
async def admin_reject(callback: CallbackQuery, bot: Bot) -> None:
    if callback.from_user.id != ADMIN_ID:
        await callback.answer("⛔ Нет доступа.", show_alert=True)
        return

    order_id = int(callback.data.split("_")[2])
    await db.update_order_status(order_id, "rejected")

    user_id = await db.get_order_user_id(order_id)
    if user_id:
        try:
            await bot.send_message(
                chat_id=user_id,
                text=f"❌ <b>Ваша заявка #{order_id} отклонена.</b>\n\nЕсли у вас есть вопросы, обратитесь к нам напрямую.",
                parse_mode="HTML",
            )
        except Exception as e:
            logger.error(f"Failed to notify user {user_id}: {e}")

    await callback.message.edit_reply_markup(reply_markup=None)
    await callback.answer(f"❌ Заявка #{order_id} отклонена.", show_alert=True)


@router.callback_query(F.data.startswith("admin_clarify_"))
async def admin_clarify(callback: CallbackQuery, state: FSMContext) -> None:
    if callback.from_user.id != ADMIN_ID:
        await callback.answer("⛔ Нет доступа.", show_alert=True)
        return

    order_id = int(callback.data.split("_")[2])
    await state.update_data(clarify_order_id=order_id)
    await state.set_state(AdminComment.waiting_comment)

    await callback.answer()
    await callback.message.answer(
        f"💬 Введите комментарий/уточнение для заявки #{order_id}:",
        reply_markup=cancel_keyboard(),
    )


@router.message(AdminComment.waiting_comment)
async def process_admin_comment(message: Message, state: FSMContext, bot: Bot) -> None:
    if message.from_user.id != ADMIN_ID:
        return

    if message.text == "❌ Отмена":
        await state.clear()
        await message.answer("Отменено.", reply_markup=main_menu_keyboard())
        return

    data = await state.get_data()
    order_id = data.get("clarify_order_id")
    comment = message.text.strip() if message.text else ""

    await db.update_order_status(order_id, "clarify", admin_comment=comment)
    await state.clear()

    user_id = await db.get_order_user_id(order_id)
    if user_id:
        try:
            await bot.send_message(
                chat_id=user_id,
                text=(
                    f"❓ <b>По заявке #{order_id} требуется уточнение:</b>\n\n"
                    f"{comment}"
                ),
                parse_mode="HTML",
            )
        except Exception as e:
            logger.error(f"Failed to notify user {user_id}: {e}")

    await message.answer(
        f"✉️ Комментарий по заявке #{order_id} отправлен клиенту.",
        reply_markup=main_menu_keyboard(),
    )


@router.callback_query(F.data.startswith("admin_delete_"))
async def admin_delete(callback: CallbackQuery) -> None:
    if callback.from_user.id != ADMIN_ID:
        await callback.answer("⛔ Нет доступа.", show_alert=True)
        return

    order_id = int(callback.data.split("_")[2])
    await db.delete_order(order_id)

    await callback.message.edit_reply_markup(reply_markup=None)
    await callback.answer(f"🗑 Заявка #{order_id} удалена.", show_alert=True)
