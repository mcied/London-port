// Recover bounded EE switch dispatches in the US main executable.
import ghidra.app.cmd.function.CreateFunctionCmd;
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.symbol.RefType;
import ghidra.program.model.symbol.SourceType;
import java.util.ArrayList;
import ghidra.program.model.pcode.JumpTable;

public class RecoverGameplaySwitches extends GhidraScript {
    private void recover(long entry, long jump, long table, long... targets) throws Exception {
        var function = getFunctionAt(toAddr(entry));
        var branch = getInstructionAt(toAddr(jump));
        if (function == null || branch == null || !branch.getFlowType().isComputed()
                || !function.getBody().contains(branch.getAddress())) {
            throw new IllegalStateException("Missing indirect branch at " + toAddr(jump));
        }
        var destinations = new ArrayList<Address>();
        for (int i = 0; i < targets.length; i++) {
            var dest = toAddr(targets[i]);
            if (getInt(toAddr(table + 4L*i)) != targets[i])
                throw new IllegalStateException("Unexpected entry in table at " + toAddr(table));
            var owner = getFunctionContaining(dest);
            if (owner != null && !owner.equals(function))
                throw new IllegalStateException("Conflicting function at " + dest);
            if (getInstructionAt(dest) == null) disassemble(dest);
            if (!destinations.contains(dest)) {
                branch.addOperandReference(0, dest, RefType.COMPUTED_JUMP, SourceType.USER_DEFINED);
            }
            destinations.add(dest);
        }
        new JumpTable(branch.getAddress(), destinations, true, 0).writeOverride(function);
        CreateFunctionCmd.fixupFunctionBody(currentProgram, function, monitor);
        for (var dest : destinations)
            if (!function.getBody().contains(dest))
                throw new IllegalStateException("Destination omitted from body at " + dest);
        println("Recovered " + destinations.size() + " table slots for " + function.getEntryPoint());
    }

    public void run() throws Exception {
        if (!"edd1a6b6472edca3b481eb17683ecf81aaac29c7248ab3b91b24389392e46afb"
                .equalsIgnoreCase(currentProgram.getExecutableSHA256()))
            throw new IllegalArgumentException("Expected the US SCUS-97133 executable");
        recover(0x2957e0, 0x295830, 0x3d2830, 0x295838, 0x295870, 0x2958c0, 0x295a20, 0x295a64);
        recover(0x1812c8, 0x1812f0, 0x3c76a0, 0x181340, 0x1812f8, 0x181300, 0x18130c,
                0x181318, 0x181328, 0x181330, 0x181354, 0x18134c);
        recover(0x251468, 0x251490, 0x3d0060, 0x251498, 0x2514a4, 0x2514bc, 0x2514c8,
                0x251514, 0x2514d4, 0x2514ec, 0x251504);
    }
}
