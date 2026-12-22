package com.cyberalerta.guardian.watch

import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.content.Context
import android.content.Intent
import androidx.core.app.NotificationCompat
import com.cyberalerta.guardian.MainActivity
import com.cyberalerta.guardian.R
import com.cyberalerta.guardian.data.Contact
import com.cyberalerta.guardian.data.Warning
import com.cyberalerta.guardian.data.whatsAppIntent
import com.cyberalerta.guardian.rules.Analysis
import com.cyberalerta.guardian.rules.Level

class Notifier(private val context: Context) {
    private val manager = context.getSystemService(NotificationManager::class.java)

    init {
        manager.createNotificationChannel(
            NotificationChannel(CHANNEL, "Avisos de golpe", NotificationManager.IMPORTANCE_HIGH),
        )
    }

    fun show(warning: Warning, analysis: Analysis, contact: Contact?) {
        val open = PendingIntent.getActivity(
            context,
            warning.id.hashCode(),
            Intent(context, MainActivity::class.java)
                .putExtra(MainActivity.EXTRA_WARNING, warning.id)
                .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK),
            PendingIntent.FLAG_IMMUTABLE or PendingIntent.FLAG_UPDATE_CURRENT,
        )
        val title = if (warning.level == Level.HIGH) "Tem cara de golpe" else "Desconfie desta mensagem"
        val text = "De ${warning.sender}. ${analysis.steps.first()}"
        val builder = NotificationCompat.Builder(context, CHANNEL)
            .setSmallIcon(R.drawable.ic_notification)
            .setColor(context.getColor(R.color.ground))
            .setContentTitle(title)
            .setContentText(text)
            .setStyle(NotificationCompat.BigTextStyle().bigText(text))
            .setPriority(NotificationCompat.PRIORITY_HIGH)
            .setContentIntent(open)
            .setAutoCancel(true)
        if (contact != null) {
            val ask = PendingIntent.getActivity(
                context,
                warning.id.hashCode() + 1,
                whatsAppIntent(contact, analysis),
                PendingIntent.FLAG_IMMUTABLE or PendingIntent.FLAG_UPDATE_CURRENT,
            )
            builder.addAction(0, "Avisar ${contact.name}", ask)
        }
        // Sem permissão o Android descarta em silêncio; o aviso continua na lista do app.
        manager.notify(warning.id.hashCode(), builder.build())
    }

    companion object {
        const val CHANNEL = "avisos_de_golpe"
    }
}
