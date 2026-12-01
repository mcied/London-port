#pragma once
// Authored host-float32 reconstruction of the original weighted normal upper
// slice. Supplied palette; no translation, inverse transpose or normalization.
namespace GetawaySourceNormalArithmetic
{
inline float Mul(float A,float B) { volatile float V=A*B;return V; }
inline float Add(float A,float B) { volatile float V=A+B;return V; }
inline void SkinOne(const float* Normal,const float* Weights,const int* Joints,
                    int Count,const float* Palette,float* Output)
{
    for(int C=0;C<3;++C) Output[C]=0.0f;
    for(int S=0;S<Count;++S)
    {
        const float* M=Palette+Joints[S]*16;
        const float X=Mul(Normal[0],Weights[S]);
        const float Y=Mul(Normal[1],Weights[S]);
        const float Z=Mul(Normal[2],Weights[S]);
        for(int C=0;C<3;++C)
        {
            float Acc=Mul(M[C],X);
            Acc=Add(Acc,Mul(M[4+C],Y));
            Acc=Add(Acc,Mul(M[8+C],Z));
            Output[C]=Add(Acc,Mul(Output[C],1.0f));
        }
    }
}
}
