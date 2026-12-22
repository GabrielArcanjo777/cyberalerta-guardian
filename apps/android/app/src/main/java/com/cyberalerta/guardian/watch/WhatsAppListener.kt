package com.cyberalerta.guardian.watch

import android.app.Notification
import android.content.ComponentName
import android.service.notification.NotificationListenerService
import android.service.notification.StatusBarNotification
import androidx.annotation.VisibleForTesting
import androidx.core.app.NotificationCompat
import com.cyberalerta.guardian.GuardianApp

data class IncomingMessage(val sender: String, val text: String, val at: Long)

/** O Android entrega aqui as notificações depois que a pessoa autoriza nas configurações. */
class WhatsAppListener : NotificationListenerService() {

    override fun onNotificationPosted(sbn: StatusBarNotification) {
        // Do próprio Guardian só interessa a mensagem do botão Testar agora.
        val watched = if (sbn.packageName == packageName) {
            sbn.notification.channelId == Notifier.TEST_CHANNEL
        } else {
            sbn.packageName in watchedPackages
        }
        if (!watched) return
        val inbox = (application as GuardianApp).inbox
        messagesIn(sbn.notification, sbn.postTime).forEach(inbox::receive)
    }

    /** Lê também o que chegou enquanto o serviço estava parado. */
    override fun onListenerConnected() {
        activeNotifications?.forEach(::onNotificationPosted)
    }

    /** Se o Android derrubar o serviço, pede para voltar. */
    override fun onListenerDisconnected() {
        requestRebind(ComponentName(this, WhatsAppListener::class.java))
    }

    companion object {
        @VisibleForTesting
        val watchedPackages: MutableSet<String> = mutableSetOf("com.whatsapp", "com.whatsapp.w4b")
    }
}

/** Mensagens recebidas que estão numa notificação. As que a própria pessoa mandou ficam de fora. */
fun messagesIn(notification: Notification, postedAt: Long): List<IncomingMessage> {
    val ignored = Notification.FLAG_GROUP_SUMMARY or Notification.FLAG_ONGOING_EVENT
    if (notification.flags and ignored != 0) return emptyList()

    val style = NotificationCompat.MessagingStyle.extractMessagingStyleFromNotification(notification)
    if (style != null) {
        return style.messages.mapNotNull { message ->
            val sender = message.person?.name?.toString() ?: return@mapNotNull null
            val text = message.text?.toString()?.takeIf(String::isNotBlank) ?: return@mapNotNull null
            IncomingMessage(sender, text, message.timestamp)
        }
    }
    val extras = notification.extras
    val text = extras.getCharSequence(Notification.EXTRA_TEXT)?.toString()?.takeIf(String::isNotBlank)
        ?: return emptyList()
    val sender = extras.getCharSequence(Notification.EXTRA_TITLE)?.toString().orEmpty()
    return listOf(IncomingMessage(sender, text, postedAt))
}
