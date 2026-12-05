#include "GetawaySourceSkinLibrary.h"
#include "UDynamicMesh.h"
#include "DynamicMesh/DynamicMesh3.h"
#include "HAL/PlatformTime.h"
#include "SourceSkinArithmetic.h"

namespace
{
// Volatile stores force each observed source float32 rounding boundary. No fused
// multiply-add, quaternion normalization, weight normalization or reassociation.
float Component(const FVector4& V, int32 I)
{
    return static_cast<float>(I == 0 ? V.X : I == 1 ? V.Y : I == 2 ? V.Z : V.W);
}
}

bool UGetawaySourceSkinLibrary::SkinAndWriteSourceBody(
    UDynamicMesh* TargetMesh, const TArray<FVector>& SourcePositions,
    const TArray<double>& SourceWeights, const TArray<int32>& SourceJoints,
    const TArray<int32>& InfluenceCounts, const TArray<FVector4>& PaletteRows,
    double DisplayScale, TArray<FVector4>& HomogeneousVertices,
    TArray<FVector>& DisplayPositions, double& UpdateMilliseconds, FString& Failure)
{
    const double Start = FPlatformTime::Seconds();
    UpdateMilliseconds = 0.0; Failure.Reset();
    HomogeneousVertices.Reset(); DisplayPositions.Reset();
    const int32 Count = SourcePositions.Num();
    if (!TargetMesh || Count <= 0 || Count > MAX_int32 / 4 ||
        SourceWeights.Num() != Count * 4 || SourceJoints.Num() != Count * 4 ||
        InfluenceCounts.Num() != Count || PaletteRows.Num() <= 0 ||
        PaletteRows.Num() % 4 != 0 || !FMath::IsFinite(DisplayScale) || DisplayScale <= 0.0)
    { Failure = TEXT("Invalid source array extents, mesh or display scale"); return false; }
    bool bMeshValid = true;
    TargetMesh->ProcessMesh([&](const UE::Geometry::FDynamicMesh3& Mesh)
    {
        for (int32 V = 0; V < Count; ++V) { if (!Mesh.IsVertex(V)) { bMeshValid = false; break; } }
    });
    if (!bMeshValid) { Failure = TEXT("Source vertex index missing from target mesh"); return false; }
    HomogeneousVertices.SetNumUninitialized(Count);
    DisplayPositions.SetNumUninitialized(Count);
    TArray<float> FloatPalette;
    FloatPalette.SetNumUninitialized(PaletteRows.Num() * 4);
    for (int32 Row = 0; Row < PaletteRows.Num(); ++Row)
    { for (int32 C = 0; C < 4; ++C) { FloatPalette[Row * 4 + C] = Component(PaletteRows[Row], C); } }
    for (int32 V = 0; V < Count; ++V)
    {
        const int32 Influences = InfluenceCounts[V];
        if (Influences < 1 || Influences > 4)
        { Failure = FString::Printf(TEXT("Invalid influence count at vertex %d"), V); return false; }
        float Output[4];
        float Weights[4] = {0.0f, 0.0f, 0.0f, 0.0f};
        for (int32 S = 0; S < Influences; ++S)
        {
            const int32 J = SourceJoints[V * 4 + S];
            if (J < 0 || J >= PaletteRows.Num() / 4)
            { Failure = FString::Printf(TEXT("Invalid palette index at vertex %d"), V); return false; }
            Weights[S] = static_cast<float>(SourceWeights[V * 4 + S]);
        }
        const float Point[3] = {static_cast<float>(SourcePositions[V].X),
                               static_cast<float>(SourcePositions[V].Y), static_cast<float>(SourcePositions[V].Z)};
        static_assert(sizeof(int32) == sizeof(int), "Source channel indices require 32-bit int");
        GetawaySourceArithmetic::SkinOne(Point, Weights, SourceJoints.GetData() + V * 4,
                                         Influences, FloatPalette.GetData(), Output);
        if (!FMath::IsFinite(Output[0]) || !FMath::IsFinite(Output[1]) ||
            !FMath::IsFinite(Output[2]) || !FMath::IsFinite(Output[3]) || Output[3] == 0.0f)
        { Failure = FString::Printf(TEXT("Invalid homogeneous result at vertex %d"), V); return false; }
        HomogeneousVertices[V] = FVector4(Output[0], Output[1], Output[2], Output[3]);
        // Two ordered double divisions reproduce the inspection Blueprint display mapping.
        DisplayPositions[V] = FVector((double(Output[0]) / double(Output[3])) / DisplayScale,
                                      (double(Output[2]) / double(Output[3])) / DisplayScale,
                                      (double(Output[1]) / double(Output[3])) / DisplayScale);
    }
    TargetMesh->EditMesh([&](UE::Geometry::FDynamicMesh3& Mesh)
    {
        for (int32 V = 0; V < Count; ++V) { Mesh.SetVertex(V, DisplayPositions[V]); }
    }, EDynamicMeshChangeType::GeneralEdit, EDynamicMeshAttributeChangeFlags::VertexPositions, false);
    UpdateMilliseconds = (FPlatformTime::Seconds() - Start) * 1000.0;
    return true;
}
