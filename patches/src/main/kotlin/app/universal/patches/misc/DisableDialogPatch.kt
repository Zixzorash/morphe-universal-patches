package app.universal.patches.misc

import app.morphe.patcher.Fingerprint
import app.morphe.patcher.extensions.InstructionExtensions.replaceInstruction
import app.morphe.patcher.methodCall
import app.morphe.patcher.patch.patch
import app.morphe.patcher.util.matchAllMethodIndicesForEach
import com.android.tools.smali.dexlib2.Opcode

val disableDialogPatch = patch(
    name = "Disable Dialog",
    description = "Nops every invoke of Landroid/app/Dialog;->show()V so dialogs never appear.",
    default = false,
) {
    execute {
        Fingerprint(
            filters = listOf(
                methodCall(
                    opcode = Opcode.INVOKE_VIRTUAL,
                    smali = "Landroid/app/Dialog;->show()V",
                ),
            ),
        ).matchAllMethodIndicesForEach(requireMatches = false) { index ->
            replaceInstruction(index, "nop")
        }
    }
}
