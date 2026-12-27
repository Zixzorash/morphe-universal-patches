package app.universal.patches.misc

import app.morphe.patcher.Fingerprint
import app.morphe.patcher.extensions.InstructionExtensions.replaceInstruction
import app.morphe.patcher.methodCall
import app.morphe.patcher.patch.patch
import app.morphe.patcher.util.matchAllMethodIndicesForEach
import com.android.tools.smali.dexlib2.Opcode

val disableToastPatch = patch(
    name = "Disable Toast",
    description = "Nops every invoke of Landroid/widget/Toast;->show()V so toasts never appear.",
    default = false,
) {
    execute {
        Fingerprint(
            filters = listOf(
                methodCall(
                    opcode = Opcode.INVOKE_VIRTUAL,
                    smali = "Landroid/widget/Toast;->show()V",
                ),
            ),
        ).matchAllMethodIndicesForEach(requireMatches = false) { index ->
            replaceInstruction(index, "nop")
        }
    }
}
