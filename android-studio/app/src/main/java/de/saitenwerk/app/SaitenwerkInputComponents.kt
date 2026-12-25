package de.saitenwerk.app

import android.content.Context
import android.graphics.Typeface
import android.view.Gravity
import android.view.View
import android.view.ViewGroup
import android.widget.ArrayAdapter
import android.widget.TextView
import androidx.appcompat.app.AlertDialog
import androidx.core.content.ContextCompat

/** Gemeinsame native Dropdown- und Dialog-Komponenten für Saitenwerk. */
object SaitenwerkInputComponents {

    private fun Context.dp(value: Int): Int =
        (value * resources.displayMetrics.density + 0.5f).toInt()

    /** Einheitlicher Spinner-Adapter mit gut lesbaren Einträgen und großen Touchflächen. */
    fun spinnerAdapter(context: Context, values: List<String>): ArrayAdapter<String> =
        object : ArrayAdapter<String>(context, R.layout.sw_spinner_item, values) {
            private fun styled(position: Int, dropdown: Boolean): TextView =
                TextView(context).apply {
                    text = getItem(position).orEmpty()
                    setTextColor(ContextCompat.getColor(context, R.color.sw_color_text_primary))
                    textSize = 14f
                    typeface = if (dropdown) SaitenwerkTypography.regular(context)
                        else SaitenwerkTypography.medium(context)
                    gravity = Gravity.CENTER_VERTICAL
                    includeFontPadding = true
                    maxLines = 2
                    setPadding(
                        context.dp(16),
                        context.dp(if (dropdown) 12 else 10),
                        context.dp(if (dropdown) 16 else 42),
                        context.dp(if (dropdown) 12 else 10)
                    )
                    minHeight = context.dp(52)
                    if (dropdown) {
                        background = ContextCompat.getDrawable(context, R.drawable.sw_dropdown_item_background)
                    } else {
                        background = android.graphics.drawable.GradientDrawable().apply {
                            cornerRadius = context.resources.getDimension(R.dimen.sw_radius_md)
                            setColor(ContextCompat.getColor(context, R.color.sw_color_surface_elevated))
                            setStroke(context.dp(1), ContextCompat.getColor(context, R.color.sw_color_outline))
                        }
                    }
                }

            override fun getView(position: Int, convertView: View?, parent: ViewGroup): View =
                styled(position, false)

            override fun getDropDownView(position: Int, convertView: View?, parent: ViewGroup): View =
                styled(position, true)
        }

    /** Einheitlicher Material-Dialog-Builder; Aktionen werden über das zentrale Theme gestaltet. */
    fun dialogBuilder(context: Context): AlertDialog.Builder =
        AlertDialog.Builder(context, R.style.ThemeOverlay_Saitenwerk_Dialog)
}
