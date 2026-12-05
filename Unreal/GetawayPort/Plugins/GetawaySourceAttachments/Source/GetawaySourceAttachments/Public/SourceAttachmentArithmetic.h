#pragma once
#include "SourceMatrixInverseArithmetic.h"
namespace GetawaySourceAttachment
{
inline float Add(float A,float B){volatile float V=A+B;return V;}
inline void Copy(const float* A,float* B){for(int I=0;I<16;++I)B[I]=A[I];}
inline void Product(const float* A,const float* B,float* Out)
{
    float Result[16];
    for(int R=0;R<4;++R)for(int C=0;C<4;++C)
    {
        float V=GetawaySourceInverse::Mul(A[R*4],B[C]);
        V=Add(V,GetawaySourceInverse::Mul(A[R*4+1],B[4+C]));
        V=Add(V,GetawaySourceInverse::Mul(A[R*4+2],B[8+C]));
        Result[R*4+C]=Add(V,GetawaySourceInverse::Mul(A[R*4+3],B[12+C]));
    }
    Copy(Result,Out);
}
inline void Diagonal(const float* XYZ,float* M)
{for(int I=0;I<16;++I)M[I]=0.0f;for(int I=0;I<3;++I)M[I*5]=XYZ[I];M[15]=1.0f;}
/** Valid nonsingular attachment inputs only. Axis matrices are source-derived constants. */
inline bool Solve(const float* Joint,const float* Parent,const float* Reference,
                  const float* BodyScale,const float* PartScale,int Part,const float* BodyGroup,
                  const float* PositiveRotation,const float* NegativeRotation,float* FourMatrices)
{
    float Inverse[16],First[16],Base[16],Scaled[16],D[16],Reciprocal[3];Copy(Joint,Inverse);
    if(!GetawaySourceInverse::Invert(Inverse))return false;
    Product(Parent,Inverse,First);
    for(int C=0;C<3;++C)
        First[12+C]=GetawaySourceInverse::Div(First[12+C],GetawaySourceInverse::Div(BodyScale[C],PartScale[C]));
    if(Part!=1)Product(First,PositiveRotation,First);
    Copy(First,FourMatrices);Copy(Reference,FourMatrices+16);
    Product(Joint,BodyGroup,Base);Diagonal(BodyScale,D);Product(D,Base,Base);
    for(int C=0;C<3;++C)Reciprocal[C]=GetawaySourceInverse::Div(1.0f,PartScale[C]);
    Diagonal(Reciprocal,D);Product(D,Base,Scaled);
    Product(NegativeRotation,Scaled,FourMatrices+32);Product(NegativeRotation,Base,FourMatrices+48);
    return true;
}
}
