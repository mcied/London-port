#include "GetawaySourceNormalsLibrary.h"
#include "SourceNormalArithmetic.h"
#include "UDynamicMesh.h"
#include "DynamicMesh/DynamicMesh3.h"
#include "DynamicMesh/DynamicMeshAttributeSet.h"
#include "DynamicMesh/DynamicMeshOverlay.h"
bool UGetawaySourceNormalsLibrary::SkinAndWriteSourceNormals(UDynamicMesh* TargetMesh,
 const TArray<FVector>& SourceNormals,const TArray<double>& SourceWeights,
 const TArray<int32>& SourceJoints,const TArray<int32>& InfluenceCounts,
 const TArray<FVector4>& PaletteRows,TArray<FVector>& RawNormals,
 TArray<FVector>& DisplayNormals,FString& Failure)
{
 Failure.Reset();RawNormals.Reset();DisplayNormals.Reset();const int32 Count=SourceNormals.Num();
 if(!TargetMesh||Count<=0||Count>MAX_int32/4||SourceWeights.Num()!=Count*4||SourceJoints.Num()!=Count*4||InfluenceCounts.Num()!=Count||PaletteRows.IsEmpty()||PaletteRows.Num()%4!=0)
 {Failure=TEXT("Invalid source normal extents or mesh");return false;}
 bool bValid=true;
 TargetMesh->ProcessMesh([&](const UE::Geometry::FDynamicMesh3& Mesh)
 {
  if(!Mesh.HasAttributes()||!Mesh.Attributes()->PrimaryNormals()){bValid=false;return;}
  const auto* Overlay=Mesh.Attributes()->PrimaryNormals();
  for(int32 V=0;V<Count;++V)if(!Mesh.IsVertex(V)){bValid=false;return;}
  for(int32 T:Mesh.TriangleIndicesItr())if(!Overlay->IsSetTriangle(T)){bValid=false;return;}
  for(int32 E:Overlay->ElementIndicesItr())if(Overlay->GetParentVertex(E)<0||Overlay->GetParentVertex(E)>=Count){bValid=false;return;}
 });
 if(!bValid){Failure=TEXT("Normal overlay topology or vertex mapping missing");return false;}
 TArray<float> Palette;Palette.SetNumUninitialized(PaletteRows.Num()*4);
 for(int32 R=0;R<PaletteRows.Num();++R)for(int32 C=0;C<4;++C)
 {
  const FVector4& Row=PaletteRows[R];const float V=static_cast<float>(C==0?Row.X:C==1?Row.Y:C==2?Row.Z:Row.W);
  if(!FMath::IsFinite(V)){Failure=TEXT("Nonfinite normal palette");return false;}Palette[R*4+C]=V;
 }
 TArray<FVector> Raw,Display;Raw.SetNumUninitialized(Count);Display.SetNumUninitialized(Count);
 for(int32 V=0;V<Count;++V)
 {
  const int32 Influences=InfluenceCounts[V];if(Influences<1||Influences>4){Failure=TEXT("Invalid normal influence count");return false;}
  float Weights[4]={};
  for(int32 S=0;S<Influences;++S)
  {
   const int32 J=SourceJoints[V*4+S];if(J<0||J>=PaletteRows.Num()/4){Failure=TEXT("Invalid normal palette index");return false;}
   Weights[S]=static_cast<float>(SourceWeights[V*4+S]);if(!FMath::IsFinite(Weights[S])){Failure=TEXT("Nonfinite normal weight");return false;}
  }
  const float N[3]={static_cast<float>(SourceNormals[V].X),static_cast<float>(SourceNormals[V].Y),static_cast<float>(SourceNormals[V].Z)};float Out[3];
  GetawaySourceNormalArithmetic::SkinOne(N,Weights,SourceJoints.GetData()+V*4,Influences,Palette.GetData(),Out);
  if(!FMath::IsFinite(Out[0])||!FMath::IsFinite(Out[1])||!FMath::IsFinite(Out[2])){Failure=TEXT("Nonfinite weighted normal");return false;}
  Raw[V]=FVector(Out[0],Out[1],Out[2]);const FVector AxisMapped(Out[0],Out[2],Out[1]);const double Length=AxisMapped.Length();
  if(!FMath::IsFinite(Length)||Length<=1e-30){Failure=TEXT("Zero display normal");return false;}
  // Target-only Y/Z swap and unit length for Unreal lighting, after source math.
  Display[V]=AxisMapped/Length;
 }
 TargetMesh->EditMesh([&](UE::Geometry::FDynamicMesh3& Mesh)
 {
  auto* Overlay=Mesh.Attributes()->PrimaryNormals();
  for(int32 E:Overlay->ElementIndicesItr())Overlay->SetElement(E,FVector3f(Display[Overlay->GetParentVertex(E)]));
 },EDynamicMeshChangeType::GeneralEdit,EDynamicMeshAttributeChangeFlags::NormalsTangents,false);
 RawNormals=MoveTemp(Raw);DisplayNormals=MoveTemp(Display);return true;
}
