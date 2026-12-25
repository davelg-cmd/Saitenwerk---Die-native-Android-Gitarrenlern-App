package de.saitenwerk.app

import android.content.Context
import android.graphics.Typeface
import android.graphics.drawable.Drawable
import android.view.Gravity
import android.view.View
import android.widget.Button
import android.widget.EditText
import android.widget.TextView
import androidx.core.content.ContextCompat
import com.google.android.material.card.MaterialCardView

/**
 * Gemeinsame, native Saitenwerk-Bausteine.
 * Alle Maße und Farben stammen aus dem zentralen Ressourcen-Designsystem.
 */
object SaitenwerkUiComponents {

    private fun Context.dp(value: Int): Int =
        (value * resources.displayMetrics.density + 0.5f).toInt()

    private fun Context.color(resourceId: Int): Int =
        ContextCompat.getColor(this, resourceId)

    /** Erstellt einen einheitlichen Button mit mindestens 48 dp Touchfläche. */
    fun button(
        context: Context,
        label: CharSequence,
        primary: Boolean = false,
        onClick: (() -> Unit)? = null
    ): Button = Button(context).apply {
        text = label
        isAllCaps = false
        textSize = 14f
        typeface = SaitenwerkTypography.medium(context)
        setTextColor(context.color(if (primary) R.color.sw_color_accent_on else R.color.sw_color_text_primary))
        gravity = Gravity.CENTER
        textAlignment = View.TEXT_ALIGNMENT_CENTER
        includeFontPadding = true
        minLines = 1
        maxLines = 2
        setLineSpacing(context.dp(2).toFloat(), 1.05f)
        setPadding(context.dp(16), context.dp(10), context.dp(16), context.dp(10))
        minHeight = context.dp(52)
        minimumHeight = context.dp(52)
        minimumWidth = 0
        stateListAnimator = null
        elevation = context.dp(if (primary) 5 else 3).toFloat()
        background = ContextCompat.getDrawable(
            context,
            if (primary) R.drawable.sw_button_primary_background
            else R.drawable.sw_button_secondary_background
        )
        contentDescription = label
        tag = if (primary) "saitenwerk-component-primary" else "saitenwerk-component"
        if (onClick != null) setOnClickListener { onClick() }
    }

    /** Erstellt eine Material-Karte mit zentralen Radien, Kontur und Elevation. */
    fun card(context: Context): MaterialCardView =
        MaterialCardView(context).apply {
            setCardBackgroundColor(context.color(R.color.sw_color_surface_elevated))
            radius = context.dp(18).toFloat()
            strokeColor = context.color(R.color.sw_color_accent_dark)
            strokeWidth = context.dp(1)
            cardElevation = context.dp(5).toFloat()
            preventCornerOverlap = true
            useCompatPadding = false
            isClickable = false
            isFocusable = false
        }

    /** Erstellt einen TextView mit der gemeinsamen Typografie und Farbe. */
    fun text(
        context: Context,
        value: CharSequence,
        sizeSp: Float = 16f,
        primary: Boolean = true,
        medium: Boolean = false
    ): TextView = TextView(context).apply {
        text = value
        textSize = sizeSp
        setTextColor(context.color(if (primary) R.color.sw_color_text_primary else R.color.sw_color_text_secondary))
        typeface = if (medium) SaitenwerkTypography.semiBold(context)
            else SaitenwerkTypography.regular(context)
        includeFontPadding = true
        setLineSpacing(context.dp(2).toFloat(), 1f)
    }

    /** Erstellt ein Eingabefeld mit sichtbarem Fokusrahmen. */
    fun input(
        context: Context,
        hintText: CharSequence,
        singleLine: Boolean = true
    ): EditText = EditText(context).apply {
        hint = hintText
        textSize = 16f
        setTextColor(context.color(R.color.sw_color_text_primary))
        setHintTextColor(context.color(R.color.sw_color_text_muted))
        typeface = SaitenwerkTypography.regular(context)
        includeFontPadding = true
        setPadding(context.dp(14), context.dp(10), context.dp(14), context.dp(10))
        minHeight = context.dp(48)
        minimumHeight = context.dp(48)
        isSingleLine = singleLine
        background = ContextCompat.getDrawable(context, R.drawable.sw_input_background)
    }
}
