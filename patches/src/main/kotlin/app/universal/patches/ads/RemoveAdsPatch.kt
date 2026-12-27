package app.universal.patches.ads

import app.morphe.patcher.Fingerprint
import app.morphe.patcher.StringComparisonType
import app.morphe.patcher.extensions.InstructionExtensions.replaceInstruction
import app.morphe.patcher.methodCall
import app.morphe.patcher.patch.patch
import app.morphe.patcher.patch.replaceStrings
import app.morphe.patcher.string
import app.morphe.patcher.util.matchAllMethodIndicesForEach
import com.android.tools.smali.dexlib2.Opcode

/**
 * Universal ad-removal (safer approximation of classic regex ad patches).
 *
 * 1) replaceStrings — AdMob unit ids + common ad/analytics host fragments
 * 2) Nops frequent ad SDK entry-point invokes
 *
 * Warning: may break apps that tightly couple ads to core flow. Test each APK.
 */
val removeAdsPatch = patch(
    name = "Remove Ads",
    description = "Universal ad reduction: replaces AdMob unit IDs / common ad domains and nops frequent loadAd/showAd call sites. May break some apps — test carefully.",
    default = false,
) {
    execute {
        // --- String replacements ---
        replaceStrings(
            string("ca-app-pub-", StringComparisonType.STARTS_WITH),
        ) { _, _, value ->
            if (value.matches(Regex("""ca-app-pub-\d{16}/\d{10}"""))) {
                "ca-app-pub-0000000000000000/0000000000"
            } else {
                null
            }
        }

        val adHostFragments = listOf(
            "doubleclick",
            "googlesyndication",
            "googleads",
            "admob",
            "adservice",
            "pagead",
            "adcolony",
            "applovin",
            "appodeal",
            "unityads",
            "vungle",
            "mopub",
            "inmobi",
            "chartboost",
            "startappservice",
            "supersonicads",
            "tapjoy",
            "flurry",
            "appsflyer",
            "crashlytics",
            "scorecardresearch",
            "amazon-ads",
            "moatads",
            "pubnative",
            "smaato",
        )

        // One search for all host fragments (prefer fewer replaceStrings passes)
        adHostFragments.forEach { fragment ->
            replaceStrings(
                string(fragment, StringComparisonType.CONTAINS),
            ) { _, _, value ->
                if (value.contains("://") || value.contains(".") || value.contains("/")) {
                    "https://localhost/blocked"
                } else {
                    null
                }
            }
        }

        // --- Call-site nop ---
        val adMethodCalls = listOf(
            "Lcom/google/android/gms/ads/AdView;->loadAd(Lcom/google/android/gms/ads/AdRequest;)V",
            "Lcom/google/android/gms/ads/InterstitialAd;->loadAd(Lcom/google/android/gms/ads/AdRequest;)V",
            "Lcom/google/android/gms/ads/InterstitialAd;->show()V",
            "Lcom/google/android/gms/ads/rewarded/RewardedAd;->show(Landroid/app/Activity;Lcom/google/android/gms/ads/OnUserEarnedRewardListener;)V",
            "Lcom/google/android/gms/ads/appopen/AppOpenAd;->show(Landroid/app/Activity;)V",
            "Lcom/google/android/gms/ads/AdLoader;->loadAd(Lcom/google/android/gms/ads/AdRequest;)V",
            "Lcom/facebook/ads/InterstitialAd;->loadAd()V",
            "Lcom/facebook/ads/InterstitialAd;->show()Z",
            "Lcom/facebook/ads/AdView;->loadAd()V",
        )

        adMethodCalls.forEach { smali ->
            Fingerprint(
                filters = listOf(
                    methodCall(
                        opcode = Opcode.INVOKE_VIRTUAL,
                        smali = smali,
                    ),
                ),
            ).matchAllMethodIndicesForEach(requireMatches = false) { index ->
                replaceInstruction(index, "nop")
            }
            Fingerprint(
                filters = listOf(
                    methodCall(
                        opcode = Opcode.INVOKE_INTERFACE,
                        smali = smali,
                    ),
                ),
            ).matchAllMethodIndicesForEach(requireMatches = false) { index ->
                replaceInstruction(index, "nop")
            }
        }

        val nameOnlyTargets = listOf("loadAd", "showAd", "showInterstitial", "showRewardedVideo")
        nameOnlyTargets.forEach { methodName ->
            Fingerprint(
                filters = listOf(
                    methodCall(
                        opcode = Opcode.INVOKE_VIRTUAL,
                        name = methodName,
                    ),
                ),
                custom = { _, classDef ->
                    val t = classDef.type.lowercase()
                    t.contains("/ads/") ||
                        t.contains("adview") ||
                        t.contains("interstitial") ||
                        t.contains("rewarded") ||
                        t.contains("admob") ||
                        t.contains("applovin") ||
                        t.contains("unity3d") ||
                        t.contains("vungle") ||
                        t.contains("facebook/ads")
                },
            ).matchAllMethodIndicesForEach(requireMatches = false) { index ->
                replaceInstruction(index, "nop")
            }
        }
    }
}
