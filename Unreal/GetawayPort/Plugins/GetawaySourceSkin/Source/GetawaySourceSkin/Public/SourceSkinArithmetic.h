#pragma once
// Portable authored reconstruction of the observed float32 position upper slice.
// Every product and sum has its own rounding boundary; no normalization/FMA.
namespace GetawaySourceArithmetic
{
inline float Mul(float A, float B) { volatile float V = A * B; return V; }
inline float Add(float A, float B) { volatile float V = A + B; return V; }
inline void SkinOne(const float* Point, const float* Weights, const int* Joints,
                    int Influences, const float* Palette, float* Output)
{
    for (int C = 0; C < 4; ++C) { Output[C] = 0.0f; }
    for (int S = 0; S < Influences; ++S)
    {
        const float* M = Palette + Joints[S] * 16;
        const float W = Weights[S];
        const float X = Mul(Point[0], W), Y = Mul(Point[1], W), Z = Mul(Point[2], W);
        for (int C = 0; C < 4; ++C)
        {
            float Acc = Mul(M[C], X);
            Acc = Add(Acc, Mul(M[4 + C], Y));
            Acc = Add(Acc, Mul(M[8 + C], Z));
            const float Contribution = Add(Acc, Mul(M[12 + C], W));
            Output[C] = Add(Output[C], Contribution);
        }
    }
}
}
