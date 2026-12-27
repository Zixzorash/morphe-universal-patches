package app.universal.patches.vidsync

import app.morphe.patcher.StringComparisonType
import app.morphe.patcher.patch.Compatibility
import app.morphe.patcher.patch.patch
import app.morphe.patcher.patch.replaceStrings
import app.morphe.patcher.string

/**
 * Corrects legacy UI claims that a Pixel profile guarantees unlimited storage.
 *
 * This patch only changes the labels shown in VidSync Pro. It does not alter
 * upload requests, device identity, Google entitlements, OAuth, or quota checks.
 */
val vidSyncProGooglePhotosQuotaDisclosurePatch = patch(
    name = "VidSync Pro • Google Photos Quota Disclosure",
    description = "Rewords Pixel XL / Pixel 2 labels so device profiles are not presented as a guarantee of unlimited Google Photos storage.",
    default = true,
) {
    compatibleWith(
        Compatibility(
            name = "VidSync Pro",
            packageName = "com.zixzorash.vidsyncpro",
        ),
    )

    execute {
        replaceStrings(
            string(
                "Pixel XL • Original Quality (Unlimited / No Quota)",
                StringComparisonType.EQUALS,
            ),
        ) { _, _, _ ->
            "Pixel XL • Original Quality (Google account quota policy applies)"
        }

        replaceStrings(
            string(
                "Pixel 2 • Storage Saver (Unlimited)",
                StringComparisonType.EQUALS,
            ),
        ) { _, _, _ ->
            "Pixel 2 • Storage Saver (Google account eligibility applies)"
        }

        replaceStrings(
            string(
                "Pixel XL • คุณภาพต้นฉบับ (ไม่จำกัดพื้นที่ / No Quota)",
                StringComparisonType.EQUALS,
            ),
        ) { _, _, _ ->
            "Pixel XL • คุณภาพต้นฉบับ (สิทธิ์พื้นที่ขึ้นอยู่กับ Google)"
        }

        replaceStrings(
            string(
                "Pixel 2 • Storage Saver (ไม่จำกัดพื้นที่)",
                StringComparisonType.EQUALS,
            ),
        ) { _, _, _ ->
            "Pixel 2 • Storage Saver (สิทธิ์พื้นที่ขึ้นอยู่กับ Google)"
        }
    }
}
