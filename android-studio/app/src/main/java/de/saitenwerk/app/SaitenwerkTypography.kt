package de.saitenwerk.app

import android.content.Context
import android.graphics.Typeface
import android.os.Build
import androidx.core.content.res.ResourcesCompat

/** Zentraler Zugriff auf die lokal eingebettete variable Inter-Schriftfamilie. */
object SaitenwerkTypography {
    private fun variable(context: Context): Typeface =
        ResourcesCompat.getFont(context, R.font.inter_regular) ?: Typeface.DEFAULT

    fun regular(context: Context): Typeface =
        if (Build.VERSION.SDK_INT >= 28) Typeface.create(variable(context), 400, false)
        else variable(context)

    fun medium(context: Context): Typeface =
        if (Build.VERSION.SDK_INT >= 28) Typeface.create(variable(context), 500, false)
        else Typeface.create(variable(context), Typeface.BOLD)

    fun semiBold(context: Context): Typeface =
        if (Build.VERSION.SDK_INT >= 28) Typeface.create(variable(context), 600, false)
        else Typeface.create(variable(context), Typeface.BOLD)
}
