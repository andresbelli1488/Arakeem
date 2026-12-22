#include "HalqavarCharacter.h"

#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "DayCycle.h"
#include "Engine/LocalPlayer.h"
#include "EnhancedInputComponent.h"
#include "EnhancedInputSubsystems.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "HalqavarHUD.h"
#include "InputAction.h"
#include "InputMappingContext.h"
#include "InputModifiers.h"
#include "LandmarkMarker.h"

namespace
{
	constexpr float WalkSpeed = 420.f;
	constexpr float SprintSpeed = 1100.f;
	constexpr float FlySpeed = 2600.f;
	constexpr float FlySprintSpeed = 11000.f;
	constexpr float KillDepth = -30000.f;
}

AHalqavarCharacter::AHalqavarCharacter()
{
	PrimaryActorTick.bCanEverTick = true;
	GetCapsuleComponent()->InitCapsuleSize(36.f, 90.f);

	Camera = CreateDefaultSubobject<UCameraComponent>(TEXT("Camera"));
	Camera->SetupAttachment(GetCapsuleComponent());
	Camera->SetRelativeLocation(FVector(0.f, 0.f, 72.f));
	Camera->bUsePawnControlRotation = true;
	Camera->SetFieldOfView(85.f);

	UCharacterMovementComponent* Move = GetCharacterMovement();
	Move->MaxWalkSpeed = WalkSpeed;
	Move->MaxFlySpeed = FlySpeed;
	Move->BrakingDecelerationFlying = 9000.f;
	Move->MaxAcceleration = 4096.f;
	Move->MaxStepHeight = 50.f;
	Move->SetWalkableFloorAngle(50.f);
	Move->JumpZVelocity = 520.f;
	Move->AirControl = 0.35f;
}

UInputAction* AHalqavarCharacter::MakeAction(const TCHAR* Name, uint8 ValueType)
{
	UInputAction* Action = NewObject<UInputAction>(this, Name);
	Action->ValueType = static_cast<EInputActionValueType>(ValueType);
	Actions.Add(Name, Action);
	return Action;
}

void AHalqavarCharacter::BuildInput()
{
	if (Mapping)
	{
		return;
	}
	Mapping = NewObject<UInputMappingContext>(this, TEXT("ExplorerMapping"));

	const uint8 Bool = static_cast<uint8>(EInputActionValueType::Boolean);
	const uint8 Axis1 = static_cast<uint8>(EInputActionValueType::Axis1D);
	const uint8 Axis2 = static_cast<uint8>(EInputActionValueType::Axis2D);

	// Maps one key onto a 2D axis action. Keys report on X; bToY moves them to Y, bNegate flips the sign.
	auto MapKey = [this](UInputAction* Action, const FKey& Key, bool bToY, bool bNegate)
	{
		FEnhancedActionKeyMapping& Entry = Mapping->MapKey(Action, Key);
		if (bToY)
		{
			Entry.Modifiers.Add(NewObject<UInputModifierSwizzleAxis>(Mapping));
		}
		if (bNegate)
		{
			Entry.Modifiers.Add(NewObject<UInputModifierNegate>(Mapping));
		}
	};

	UInputAction* Move = MakeAction(TEXT("Move"), Axis2);
	MapKey(Move, EKeys::W, true, false);
	MapKey(Move, EKeys::S, true, true);
	MapKey(Move, EKeys::D, false, false);
	MapKey(Move, EKeys::A, false, true);
	Mapping->MapKey(Move, EKeys::Gamepad_Left2D).Modifiers.Add(NewObject<UInputModifierDeadZone>(Mapping));

	UInputAction* Look = MakeAction(TEXT("Look"), Axis2);
	{
		UInputModifierNegate* FlipY = NewObject<UInputModifierNegate>(Mapping);
		FlipY->bX = false;
		FlipY->bZ = false;
		Mapping->MapKey(Look, EKeys::Mouse2D).Modifiers.Add(FlipY);
		Mapping->MapKey(Look, EKeys::Gamepad_Right2D).Modifiers.Add(NewObject<UInputModifierDeadZone>(Mapping));
	}

	UInputAction* Rise = MakeAction(TEXT("Rise"), Axis1);
	MapKey(Rise, EKeys::SpaceBar, false, false);
	MapKey(Rise, EKeys::LeftControl, false, true);
	MapKey(Rise, EKeys::Gamepad_FaceButton_Bottom, false, false);
	MapKey(Rise, EKeys::Gamepad_FaceButton_Right, false, true);

	UInputAction* Sprint = MakeAction(TEXT("Sprint"), Bool);
	Mapping->MapKey(Sprint, EKeys::LeftShift);
	Mapping->MapKey(Sprint, EKeys::Gamepad_LeftThumbstick);

	UInputAction* Time = MakeAction(TEXT("Time"), Axis1);
	MapKey(Time, EKeys::RightBracket, false, false);
	MapKey(Time, EKeys::LeftBracket, false, true);

	Mapping->MapKey(MakeAction(TEXT("Fly"), Bool), EKeys::F);
	Mapping->MapKey(Actions[TEXT("Fly")], EKeys::Gamepad_FaceButton_Top);
	Mapping->MapKey(MakeAction(TEXT("Help"), Bool), EKeys::H);
	Mapping->MapKey(MakeAction(TEXT("Next"), Bool), EKeys::E);
	Mapping->MapKey(Actions[TEXT("Next")], EKeys::Gamepad_RightShoulder);
	Mapping->MapKey(MakeAction(TEXT("Previous"), Bool), EKeys::Q);
	Mapping->MapKey(Actions[TEXT("Previous")], EKeys::Gamepad_LeftShoulder);
}

void AHalqavarCharacter::SetupPlayerInputComponent(UInputComponent* PlayerInputComponent)
{
	Super::SetupPlayerInputComponent(PlayerInputComponent);
	BuildInput();

	UEnhancedInputComponent* Input = CastChecked<UEnhancedInputComponent>(PlayerInputComponent);
	Input->BindAction(Actions[TEXT("Move")], ETriggerEvent::Triggered, this, &AHalqavarCharacter::OnMove);
	Input->BindAction(Actions[TEXT("Look")], ETriggerEvent::Triggered, this, &AHalqavarCharacter::OnLook);
	Input->BindAction(Actions[TEXT("Rise")], ETriggerEvent::Triggered, this, &AHalqavarCharacter::OnRise);
	Input->BindAction(Actions[TEXT("Sprint")], ETriggerEvent::Triggered, this, &AHalqavarCharacter::OnSprint);
	Input->BindAction(Actions[TEXT("Sprint")], ETriggerEvent::Completed, this, &AHalqavarCharacter::OnSprint);
	Input->BindAction(Actions[TEXT("Time")], ETriggerEvent::Triggered, this, &AHalqavarCharacter::OnTime);
	Input->BindAction(Actions[TEXT("Fly")], ETriggerEvent::Started, this, &AHalqavarCharacter::OnToggleFly);
	Input->BindAction(Actions[TEXT("Help")], ETriggerEvent::Started, this, &AHalqavarCharacter::OnToggleHelp);
	Input->BindAction(Actions[TEXT("Next")], ETriggerEvent::Started, this, &AHalqavarCharacter::OnNextLandmark);
	Input->BindAction(Actions[TEXT("Previous")], ETriggerEvent::Started, this, &AHalqavarCharacter::OnPreviousLandmark);
}

void AHalqavarCharacter::PawnClientRestart()
{
	Super::PawnClientRestart();
	const APlayerController* PC = Cast<APlayerController>(GetController());
	if (!PC || !PC->GetLocalPlayer())
	{
		return;
	}
	if (auto* Subsystem = PC->GetLocalPlayer()->GetSubsystem<UEnhancedInputLocalPlayerSubsystem>())
	{
		BuildInput();
		Subsystem->ClearAllMappings();
		Subsystem->AddMappingContext(Mapping, 0);
	}
}

void AHalqavarCharacter::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);

	const UCharacterMovementComponent* Move = GetCharacterMovement();
	if (Move->IsMovingOnGround())
	{
		LastSafeLocation = GetActorLocation();
		bHasSafeLocation = true;
	}
	else if (GetActorLocation().Z < KillDepth && bHasSafeLocation)
	{
		GetCharacterMovement()->StopMovementImmediately();
		SetActorLocation(LastSafeLocation + FVector(0.f, 0.f, 50.f), false, nullptr, ETeleportType::TeleportPhysics);
	}
}

void AHalqavarCharacter::OnMove(const FInputActionValue& Value)
{
	const FVector2D Axis = Value.Get<FVector2D>();
	const FRotator Control = GetControlRotation();
	const FRotator Frame = bFlying ? Control : FRotator(0.f, Control.Yaw, 0.f);
	AddMovementInput(FRotationMatrix(Frame).GetUnitAxis(EAxis::X), Axis.Y);
	AddMovementInput(FRotationMatrix(Frame).GetUnitAxis(EAxis::Y), Axis.X);
}

void AHalqavarCharacter::OnLook(const FInputActionValue& Value)
{
	const FVector2D Axis = Value.Get<FVector2D>();
	AddControllerYawInput(Axis.X);
	AddControllerPitchInput(Axis.Y);
}

void AHalqavarCharacter::OnRise(const FInputActionValue& Value)
{
	const float Axis = Value.Get<float>();
	if (bFlying)
	{
		AddMovementInput(FVector::UpVector, Axis);
	}
	else if (Axis > 0.f)
	{
		Jump();
	}
}

void AHalqavarCharacter::OnSprint(const FInputActionValue& Value)
{
	bSprinting = Value.Get<bool>();
	UCharacterMovementComponent* Move = GetCharacterMovement();
	Move->MaxWalkSpeed = bSprinting ? SprintSpeed : WalkSpeed;
	Move->MaxFlySpeed = bSprinting ? FlySprintSpeed : FlySpeed;
	Move->MaxAcceleration = bSprinting ? 16000.f : 4096.f;
}

void AHalqavarCharacter::SetFlying(bool bInFlying)
{
	bFlying = bInFlying;
	GetCharacterMovement()->SetMovementMode(bFlying ? MOVE_Flying : MOVE_Falling);
	// Solid even in flight: passing through walls would show the hollow insides of buildings.
}

void AHalqavarCharacter::OnToggleFly()
{
	SetFlying(!bFlying);
}

void AHalqavarCharacter::OnToggleHelp()
{
	if (const APlayerController* PC = Cast<APlayerController>(GetController()))
	{
		if (AHalqavarHUD* HUD = PC->GetHUD<AHalqavarHUD>())
		{
			HUD->ToggleHelp();
		}
	}
}

void AHalqavarCharacter::OnTime(const FInputActionValue& Value)
{
	if (ADayCycle* Cycle = ADayCycle::Find(GetWorld()))
	{
		Cycle->AdvanceHours(Value.Get<float>() * GetWorld()->GetDeltaSeconds() * 2.5f);
	}
}

void AHalqavarCharacter::OnNextLandmark()
{
	CycleLandmark(1);
}

void AHalqavarCharacter::OnPreviousLandmark()
{
	CycleLandmark(-1);
}

void AHalqavarCharacter::CycleLandmark(int32 Step)
{
	const TArray<ALandmarkMarker*> Landmarks = ALandmarkMarker::GetSorted(GetWorld());
	if (Landmarks.IsEmpty())
	{
		return;
	}
	const int32 Start = LandmarkIndex < 0 ? (Step > 0 ? -1 : 0) : LandmarkIndex;
	LandmarkIndex = (Start + Step + Landmarks.Num()) % Landmarks.Num();
	TravelTo(*Landmarks[LandmarkIndex]);
}

void AHalqavarCharacter::TravelTo(const ALandmarkMarker& Landmark)
{
	GetCharacterMovement()->StopMovementImmediately();
	SetActorLocation(Landmark.GetActorLocation(), false, nullptr, ETeleportType::TeleportPhysics);
	if (AController* Ctl = GetController())
	{
		Ctl->SetControlRotation(Landmark.GetActorRotation());
	}
	SetFlying(Landmark.bAerial);
}
