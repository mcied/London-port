// Ghidra script for the US SCUS-97133 executable.
import ghidra.app.script.GhidraScript;
import ghidra.program.model.symbol.SourceType;

public class LabelGameplayCells extends GhidraScript {
    private void name(long address, String descriptiveName) throws Exception {
        var entry = toAddr(address);
        var function = getFunctionAt(entry);
        if (function == null) {
            if (getFunctionContaining(entry) != null) {
                throw new IllegalStateException("Overlapping function at " + entry);
            }
            if (getInstructionAt(entry) == null) disassemble(entry);
            function = createFunction(entry, descriptiveName);
            if (function == null) throw new IllegalStateException("Cannot define function at " + entry);
        } else if (!function.getName().equals(descriptiveName)) {
            if (function.getSymbol().getSource() != SourceType.DEFAULT &&
                !function.getName().equals("streaming_" + Long.toHexString(address))) {
                println("Keeping existing name " + function.getName() + " at " + entry);
                return;
            }
            function.setName(descriptiveName, SourceType.USER_DEFINED);
        }
        println(entry + " " + function.getName());
    }

    public void run() throws Exception {
        if (!"edd1a6b6472edca3b481eb17683ecf81aaac29c7248ab3b91b24389392e46afb"
                .equalsIgnoreCase(currentProgram.getExecutableSHA256())) {
            throw new IllegalArgumentException("Expected the US SCUS-97133 executable");
        }
        name(0x29a9b0, "DispatchPauseUpdate");
        name(0x139e50, "DispatchCameraUpdate");
        name(0x290568, "AdvanceCampaignPosition");
        name(0x2906b8, "DecodeCampaignSlot");
        name(0x290aa8, "GetMissionFileNumber");
        name(0x27a138, "TickCutscenePlayback");
        name(0x139140, "UpdateGameplayCamera");
        name(0x139668, "StartMissionCameraTransition");
        name(0x1396f8, "AdvanceMissionCameraTransition");
        name(0x29dd18, "CountMotionSamplesAndRewind");
        name(0x29d4e0, "RewindMotionStream");
        name(0x137ae8, "InitGameplayCamera");
        name(0x271e20, "OnMissionBufferReady");
        name(0x273518, "ParseMissionChunks");
        name(0x170de8, "GetCharacterCellTracker");
        name(0x1c1fb8, "SetCellTrackerPositionAndID");
        name(0x1c1ff8, "CopyCellTracker");
        name(0x1c20b8, "MoveFromCellTracker");
        name(0x1c20e0, "TraceMovementIntoCellTracker");
        name(0x206410, "FindCrossedCellPortal");
        name(0x213988, "PublishGameplayCellID");
        name(0x26deb8, "OnGroupReadComplete");
        name(0x206350, "ComputePortalPlane");
        name(0x274e60, "RelocateCellPortalList");
        name(0x170c98, "WriteAcceptedCharacterMove");
        name(0x1702d8, "ReseedCharacterCellTrackers");
        name(0x137f20, "ResetGameplayCameraSubject");
        name(0x270a40, "BeginCutsceneStreamingHold");
        name(0x270a80, "EndCutsceneStreamingHold");
        name(0x26e050, "RequestWorldGroup");
        name(0x26e1b0, "ComputeStreamingBearingDifference");
        name(0x26f1e0, "SelectWorldGroupForStreaming");
        name(0x2703e8, "RetireWorldGroup");
    }
}
