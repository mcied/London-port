#include "GetawaySourceAttachmentsLibrary.h"
#include "SourceAttachmentArithmetic.h"
namespace
{
bool Read(const TArray<FVector4>& Rows,float* M)
{
    if(Rows.Num()!=4)return false;
    for(int R=0;R<4;++R)
    {
        M[R*4]=float(Rows[R].X);M[R*4+1]=float(Rows[R].Y);M[R*4+2]=float(Rows[R].Z);M[R*4+3]=float(Rows[R].W);
        for(int C=0;C<4;++C)if(!FMath::IsFinite(M[R*4+C]))return false;
    }
    return true;
}
void Write(const float* M,TArray<FVector4>& Rows)
{Rows.SetNumUninitialized(4);for(int R=0;R<4;++R)Rows[R]=FVector4(M[R*4],M[R*4+1],M[R*4+2],M[R*4+3]);}
}
bool UGetawaySourceAttachmentsLibrary::ComputeSourceAttachment(const TArray<FVector4>& Joint,
    const TArray<FVector4>& Parent,const TArray<FVector4>& Reference,FVector BodyScale,FVector PartScale,
    int32 Part,const TArray<FVector4>& BodyGroup,const TArray<FVector4>& PositiveRotation,
    const TArray<FVector4>& NegativeRotation,TArray<FVector4>& ExtraFirst,TArray<FVector4>& ExtraSecond,
    TArray<FVector4>& Group1120,TArray<FVector4>& Group1160,FString& Failure)
{
    ExtraFirst.Reset();ExtraSecond.Reset();Group1120.Reset();Group1160.Reset();Failure.Reset();
    float J[16],P[16],Ref[16],G[16],Positive[16],Negative[16],Out[64];
    const float B[3]={float(BodyScale.X),float(BodyScale.Y),float(BodyScale.Z)};
    const float S[3]={float(PartScale.X),float(PartScale.Y),float(PartScale.Z)};
    if(Part<1||Part>3||!Read(Joint,J)||!Read(Parent,P)||!Read(Reference,Ref)||!Read(BodyGroup,G)||!Read(PositiveRotation,Positive)||!Read(NegativeRotation,Negative))
    {Failure=TEXT("Invalid attachment part or matrix rows");return false;}
    for(int C=0;C<3;++C)if(!FMath::IsFinite(B[C])||!FMath::IsFinite(S[C])||B[C]<=0.0f||S[C]<=0.0f)
    {Failure=TEXT("Invalid attachment scale");return false;}
    // The original caller ignores inverse failure. This inspection wrapper rejects
    // singular joints rather than presenting its partial matrix as a valid pose.
    if(!GetawaySourceAttachment::Solve(J,P,Ref,B,S,Part,G,Positive,Negative,Out))
    {Failure=TEXT("Singular source attachment joint");return false;}
    for(float V:Out)if(!FMath::IsFinite(V)){Failure=TEXT("Nonfinite source attachment output");return false;}
    Write(Out,ExtraFirst);Write(Out+16,ExtraSecond);Write(Out+32,Group1120);Write(Out+48,Group1160);return true;
}
bool UGetawaySourceAttachmentsLibrary::MultiplySourceMatrices(const TArray<FVector4>& A,const TArray<FVector4>& B,TArray<FVector4>& Result)
{float Left[16],Right[16],Out[16];Result.Reset();if(!Read(A,Left)||!Read(B,Right))return false;GetawaySourceAttachment::Product(Left,Right,Out);Write(Out,Result);return true;}
bool UGetawaySourceAttachmentsLibrary::InvertSourceMatrix(const TArray<FVector4>& Input,TArray<FVector4>& Result)
{float M[16];Result.Reset();if(!Read(Input,M))return false;const bool Success=GetawaySourceInverse::Invert(M);Write(M,Result);return Success;}
