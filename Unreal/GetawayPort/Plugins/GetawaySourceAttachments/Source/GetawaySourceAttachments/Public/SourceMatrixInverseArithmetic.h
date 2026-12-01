#pragma once
#include <cmath>
namespace GetawaySourceInverse
{
inline float Mul(float A,float B) { volatile float V=A*B;return V; }
inline float Sub(float A,float B) { volatile float V=A-B;return V; }
inline float Div(float A,float B) { volatile float V=A/B;return V; }
/** Authored reconstruction of 001f9170, including pivot tie order and partial failure mutation. */
inline bool Invert(float* Matrix)
{
    int Used[4]={0,0,0,0},Rows[4]={0,0,0,0},Cols[4]={0,0,0,0};
    int IRow=0,ICol=0;
    for(int I=0;I<4;++I)
    {
        float Biggest=0.0f;
        for(int J=0;J<4;++J) if(Used[J]!=1)
            for(int K=0;K<4;++K)
            {
                if(Used[K]==0)
                {
                    const float Value=std::fabs(Matrix[J*4+K]);
                    if(Biggest<=Value){Biggest=Value;IRow=J;ICol=K;}
                }
                else if(Used[K]>1)return false;
            }
        ++Used[ICol];
        if(IRow!=ICol)for(int C=0;C<4;++C){const float V=Matrix[IRow*4+C];Matrix[IRow*4+C]=Matrix[ICol*4+C];Matrix[ICol*4+C]=V;}
        Rows[I]=IRow;Cols[I]=ICol;
        const float Pivot=Matrix[ICol*4+ICol];
        if(Pivot==0.0f)return false;
        const float Reciprocal=Div(1.0f,Pivot);Matrix[ICol*4+ICol]=1.0f;
        for(int C=0;C<4;++C)Matrix[ICol*4+C]=Mul(Matrix[ICol*4+C],Reciprocal);
        for(int J=0;J<4;++J)if(J!=ICol)
        {
            const float Multiplier=Matrix[J*4+ICol];Matrix[J*4+ICol]=0.0f;
            for(int C=0;C<4;++C)Matrix[J*4+C]=Sub(Matrix[J*4+C],Mul(Matrix[ICol*4+C],Multiplier));
        }
    }
    for(int I=3;I>=0;--I)if(Rows[I]!=Cols[I])
        for(int R=0;R<4;++R){const float V=Matrix[R*4+Rows[I]];Matrix[R*4+Rows[I]]=Matrix[R*4+Cols[I]];Matrix[R*4+Cols[I]]=V;}
    return true;
}
}
