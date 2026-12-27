package app.universal.patches.misc

import app.morphe.patcher.Fingerprint
import app.morphe.patcher.extensions.InstructionExtensions.replaceInstruction
import app.morphe.patcher.methodCall
import app.morphe.patcher.patch.patch
import app.morphe.patcher.util.matchAllMethodIndicesForEach
import com.android.tools.smali.dexlib2.Opcode

val disableDialogAndToastPatch = patch(
    name = "Disable Dialog & Toast",
    description = "Nops every invoke of Dialog.show() and Toast.show().",
    default = false,
) {
    execute {
        listOf(
            "Landroid/app/Dialog;->show()V",
            "Landroid/widget/Toast;->show()V",
        ).forEach { smali ->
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
        }
    }
}
