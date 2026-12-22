#include "HalqavarHUD.h"

#include "DayCycle.h"
#include "Engine/Canvas.h"
#include "Engine/Engine.h"
#include "Engine/Font.h"
#include "HalqavarCharacter.h"
#include "LandmarkMarker.h"

namespace
{
	const FLinearColor Lime(0.93f, 0.90f, 0.82f, 1.f);
	const FLinearColor Plate(0.02f, 0.015f, 0.02f, 0.55f);  // behind text, so it reads over sunlit plaster
	constexpr double AnnounceSeconds = 7.0;
}

void AHalqavarHUD::DrawLine(const FString& Text, float X, float Y, float Scale, const FLinearColor& Color, bool bCentered)
{
	UFont* Font = GEngine->GetLargeFont();
	float W = 0.f, H = 0.f;
	GetTextSize(Text, W, H, Font, Scale);
	const float Left = bCentered ? X - W * 0.5f : X;
	FLinearColor Shadow(0.f, 0.f, 0.f, Color.A * 0.7f);
	DrawText(Text, Shadow, Left + 2.f, Y + 2.f, Font, Scale);
	DrawText(Text, Color, Left, Y, Font, Scale);
}

const ALandmarkMarker* AHalqavarHUD::FindCurrentPlace(const FVector& Location) const
{
	// The smallest area that contains the player wins, so a hall inside a ward is announced over the ward.
	const ALandmarkMarker* Best = nullptr;
	for (const ALandmarkMarker* Landmark : Landmarks)
	{
		if (Landmark && FVector::Dist2D(Location, Landmark->Focus) <= Landmark->Radius && (!Best || Landmark->Radius < Best->Radius))
		{
			Best = Landmark;
		}
	}
	return Best;
}

void AHalqavarHUD::DrawHUD()
{
	Super::DrawHUD();
	const APawn* Pawn = GetOwningPawn();
	if (bHidden || !Canvas || !Pawn)
	{
		return;
	}
	if (Landmarks.IsEmpty())
	{
		for (ALandmarkMarker* Landmark : ALandmarkMarker::GetSorted(GetWorld()))
		{
			Landmarks.Add(Landmark);
		}
	}

	const float Unit = Canvas->ClipY / 1080.f;
	const double Now = GetWorld()->GetTimeSeconds();
	const ALandmarkMarker* Place = FindCurrentPlace(Pawn->GetActorLocation());
	if (Place != Current.Get())
	{
		Current = Place;
		EnteredAt = Now;
	}
	if (Place && Now - EnteredAt < AnnounceSeconds)
	{
		const float T = static_cast<float>((Now - EnteredAt) / AnnounceSeconds);
		const float Alpha = FMath::SmoothStep(0.f, 0.12f, T) * (1.f - FMath::SmoothStep(0.8f, 1.f, T));
		float BlurbWidth = 0.f, BlurbHeight = 0.f;
		GetTextSize(Place->Blurb, BlurbWidth, BlurbHeight, GEngine->GetLargeFont(), 1.6f * Unit);
		const float PlateWidth = BlurbWidth + 80.f * Unit;
		DrawRect(Plate.CopyWithNewOpacity(Plate.A * Alpha), (Canvas->ClipX - PlateWidth) * 0.5f, 134.f * Unit, PlateWidth, 134.f * Unit);
		DrawLine(Place->Title, Canvas->ClipX * 0.5f, 150.f * Unit, 2.6f * Unit, Lime.CopyWithNewOpacity(Alpha), true);
		DrawLine(Place->Blurb, Canvas->ClipX * 0.5f, 222.f * Unit, 1.6f * Unit, Lime.CopyWithNewOpacity(Alpha), true);
	}

	const ADayCycle* Cycle = ADayCycle::Find(GetWorld());
	const float Hour = Cycle ? Cycle->Hour : 0.f;
	const AHalqavarCharacter* Explorer = Cast<AHalqavarCharacter>(Pawn);
	const FString Status = FString::Printf(TEXT("%s   %02d:%02d   %s"),
		Place ? *Place->Title : TEXT("Open desert"),
		FMath::FloorToInt(Hour), FMath::FloorToInt(FMath::Frac(Hour) * 60.f),
		Explorer && Explorer->IsFlyingFree() ? TEXT("Flying") : TEXT("On foot"));
	DrawLine(Status, 40.f * Unit, Canvas->ClipY - 70.f * Unit, 1.5f * Unit, Lime);

	if (bShowHelp)
	{
		static const TCHAR* Lines[] = {
			TEXT("WASD  move      Shift  sprint      Space  jump / rise      Ctrl  sink"),
			TEXT("F  fly on/off      Q / E  previous / next place      [ / ]  turn back / advance time"),
			TEXT("H  hide this help"),
		};
		const float Step = 36.f * Unit;
		DrawRect(Plate, 24.f * Unit, 24.f * Unit, 700.f * Unit, UE_ARRAY_COUNT(Lines) * Step + 24.f * Unit);
		float Y = 38.f * Unit;
		for (const TCHAR* Line : Lines)
		{
			DrawLine(Line, 44.f * Unit, Y, 1.4f * Unit, Lime);
			Y += Step;
		}
	}
}
