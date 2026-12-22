#include "DayCycle.h"

#include "Components/DirectionalLightComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SceneComponent.h"
#include "Engine/DirectionalLight.h"
#include "Engine/PointLight.h"
#include "Engine/PostProcessVolume.h"
#include "EngineUtils.h"
#include "Materials/MaterialParameterCollection.h"
#include "Materials/MaterialParameterCollectionInstance.h"

namespace
{
	constexpr float MaxElevation = 68.f;
	constexpr float SunLux = 90000.f;
	constexpr float MoonLux = 0.6f;
	constexpr float DayMinExposure = 11.8f;   // EV100
	constexpr float NightMinExposure = 0.5f;
}

ADayCycle::ADayCycle()
{
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
}

void ADayCycle::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	Apply();
}

void ADayCycle::BeginPlay()
{
	Super::BeginPlay();
	Apply();
}

ADayCycle* ADayCycle::Find(const UWorld* World)
{
	TActorIterator<ADayCycle> It(World);
	return It ? *It : nullptr;
}

float ADayCycle::SunElevation(float InHour)
{
	return MaxElevation * FMath::Sin((InHour - 6.f) / 12.f * UE_PI);
}

void ADayCycle::SetHour(float InHour)
{
	Hour = FMath::Fmod(FMath::Fmod(InHour, 24.f) + 24.f, 24.f);
	Apply();
}

void ADayCycle::Apply()
{
	const float Elevation = SunElevation(Hour);
	// Rises in the east (+X, over the gate) and swings through the south (+Y) to set behind the western escarpment.
	const float Azimuth = (Hour - 6.f) / 12.f * 180.f;
	const float Night = 1.f - FMath::SmoothStep(-3.f, 9.f, Elevation);

	if (Sun)
	{
		Sun->SetActorRotation(FRotator(-Elevation, Azimuth + 180.f, 0.f));
		UDirectionalLightComponent* Light = Cast<UDirectionalLightComponent>(Sun->GetLightComponent());
		Light->SetIntensity(SunLux * FMath::SmoothStep(-4.f, 3.f, Elevation));
		Light->SetCastShadows(Elevation > -2.f);
	}
	if (Moon)
	{
		Moon->GetLightComponent()->SetIntensity(MoonLux * (1.f - FMath::SmoothStep(-8.f, 0.f, Elevation)));
	}
	if (Grade)
	{
		Grade->Settings.bOverride_AutoExposureMinBrightness = true;
		Grade->Settings.AutoExposureMinBrightness = FMath::Lerp(DayMinExposure, NightMinExposure, Night);
	}
	for (APointLight* Lamp : Lamps)
	{
		if (Lamp)
		{
			Lamp->GetLightComponent()->SetIntensity(LampIntensity * Night);
			Lamp->GetLightComponent()->SetVisibility(Night > 0.02f);
		}
	}
	if (CityParameters && GetWorld() && GetWorld()->IsGameWorld())
	{
		if (UMaterialParameterCollectionInstance* Instance = GetWorld()->GetParameterCollectionInstance(CityParameters))
		{
			Instance->SetScalarParameterValue(TEXT("Night"), Night);
		}
	}
}
